"""Paylaşım süresi (son kullanma tarihi) ve yönetici erişim kontrolü.

Ortam değişkenleri:
- ACCESS_EXPIRES_AT     : Bitiş tarih/saati (ör. '2026-12-21T23:59:00+03:00' veya '2026-12-21 23:59').
                          Saat dilimi belirtilmezse Türkiye saati (UTC+03:00) kabul edilir.
                          Boş bırakılırsa süre kısıtlaması devre dışıdır.
- ADMIN_ACCESS_KEY      : Süre dolsa bile uygulama sahibinin erişebilmesi için gizli şifre.
                          Tarayıcıda '/?admin_key=SIFRE' adresine girerek veya kilit ekranındaki
                          'Yönetici Girişi' kutusundan giriş yapılarak etkinleştirilir.
- UNLIMITED_ACCESS_KEYS : Seçili öğrencilere süresiz erişim vermek için virgülle ayrılmış
                          kod listesi (ör. 'ahmet2026,ayse2026'). Tarayıcıda '/?access_key=KOD'
                          veya kilit ekranındaki 'Süresiz Erişim Kodu' alanından girilir.
- ACCESS_EXPIRED_MESSAGE: Süre dolduğunda gösterilecek özel açıklama metni (isteğe bağlı).
"""

from __future__ import annotations

import hmac
import html
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Request

TR_TZ = timezone(timedelta(hours=3))
ADMIN_COOKIE_NAME = "tbdy_admin_key"
UNLIMITED_COOKIE_NAME = "tbdy_access_key"
DEFAULT_EXPIRED_MESSAGE = "Bu uygulamanın paylaşım / kullanım süresi dolmuştur."


@dataclass(frozen=True)
class AccessStatus:
    enabled: bool
    expired: bool
    is_admin: bool
    is_unlimited: bool
    expires_at: datetime | None
    remaining_seconds: int | None
    message: str
    admin_configured: bool
    unlimited_configured: bool

    def to_dict(self) -> dict[str, Any]:
        expires_tr = self.expires_at.astimezone(TR_TZ) if self.expires_at else None
        return {
            "enabled": self.enabled,
            "expired": self.expired,
            "is_admin": self.is_admin,
            "is_unlimited": self.is_unlimited,
            "expires_at": expires_tr.isoformat() if expires_tr else None,
            "expires_at_display": expires_tr.strftime("%d.%m.%Y %H:%M") if expires_tr else None,
            "remaining_seconds": self.remaining_seconds,
            "message": self.message,
            "admin_configured": self.admin_configured,
            "unlimited_configured": self.unlimited_configured,
        }


def parse_expires_at(raw: str | None) -> datetime | None:
    """ISO-8601 veya 'YYYY-MM-DD HH:MM' tarihini timezone-aware datetime'a çevirir."""
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TR_TZ)
    return dt.astimezone(timezone.utc)


def get_admin_key() -> str:
    return os.environ.get("ADMIN_ACCESS_KEY", "").strip()


def get_unlimited_keys() -> list[str]:
    raw = os.environ.get("UNLIMITED_ACCESS_KEYS", "")
    if not raw.strip():
        return []
    parts = raw.replace("\n", ",").replace(";", ",").split(",")
    return [p.strip() for p in parts if p.strip()]


def verify_admin_key(candidate: str | None) -> bool:
    expected = get_admin_key()
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate.strip(), expected)


def verify_unlimited_key(candidate: str | None) -> bool:
    if not candidate:
        return False
    keys = get_unlimited_keys()
    if not keys:
        return False
    cleaned = candidate.strip()
    matched = False
    for expected in keys:
        if hmac.compare_digest(cleaned, expected):
            matched = True
    return matched


def is_admin_request(request: Request) -> bool:
    """İstekte geçerli yönetici çerezi, başlığı veya sorgu anahtarı var mı kontrol eder."""
    expected = get_admin_key()
    if not expected:
        return False
    for candidate in (
        request.cookies.get(ADMIN_COOKIE_NAME),
        request.headers.get("X-Admin-Key"),
        request.query_params.get("admin_key"),
    ):
        if candidate and hmac.compare_digest(candidate.strip(), expected):
            return True
    return False


def is_unlimited_request(request: Request) -> bool:
    """İstekte geçerli süresiz öğrenci erişim kodu var mı kontrol eder."""
    if not get_unlimited_keys():
        return False
    for candidate in (
        request.cookies.get(UNLIMITED_COOKIE_NAME),
        request.headers.get("X-Access-Key"),
        request.query_params.get("access_key"),
    ):
        if verify_unlimited_key(candidate):
            return True
    return False


def get_access_status(request: Request, now_utc: datetime | None = None) -> AccessStatus:
    """Geçerli istek için süre sınırı, süresiz kod ve yönetici durumunu hesaplar."""
    expires_utc = parse_expires_at(os.environ.get("ACCESS_EXPIRES_AT"))
    admin_configured = bool(get_admin_key())
    unlimited_configured = bool(get_unlimited_keys())
    is_admin = is_admin_request(request)
    is_unlimited = is_unlimited_request(request)
    message = os.environ.get("ACCESS_EXPIRED_MESSAGE", "").strip() or DEFAULT_EXPIRED_MESSAGE

    if expires_utc is None:
        return AccessStatus(
            enabled=False,
            expired=False,
            is_admin=is_admin,
            is_unlimited=is_unlimited,
            expires_at=None,
            remaining_seconds=None,
            message=message,
            admin_configured=admin_configured,
            unlimited_configured=unlimited_configured,
        )

    now = now_utc or datetime.now(timezone.utc)
    delta_sec = int((expires_utc - now).total_seconds())
    raw_expired = delta_sec <= 0
    remaining = max(0, delta_sec)

    return AccessStatus(
        enabled=True,
        expired=raw_expired and not is_admin and not is_unlimited,
        is_admin=is_admin,
        is_unlimited=is_unlimited,
        expires_at=expires_utc,
        remaining_seconds=remaining,
        message=message,
        admin_configured=admin_configured,
        unlimited_configured=unlimited_configured,
    )


def render_expired_html(status: AccessStatus) -> str:
    """Süre dolduğunda gösterilecek mobil uyumlu Türkçe bilgilendirme ve yönetici giriş sayfası."""
    safe_msg = html.escape(status.message)
    expires_label = ""
    if status.expires_at is not None:
        tr_dt = status.expires_at.astimezone(TR_TZ)
        expires_label = f'<p class="meta">Erişim bitiş zamanı: <strong>{tr_dt.strftime("%d.%m.%Y %H:%M")} (TSİ)</strong></p>'

    unlimited_block = ""
    if status.unlimited_configured:
        unlimited_block = """
        <div class="access-box">
          <p class="access-title">Süresiz erişim kodunuz varsa girin:</p>
          <form id="access-login-form" class="admin-form">
            <input id="access-key-input" type="text" placeholder="Erişim kodu" autocomplete="off" required />
            <button type="submit">Devam Et</button>
          </form>
          <p id="access-error" class="admin-error" hidden></p>
        </div>
        <script>
          document.getElementById("access-login-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const key = document.getElementById("access-key-input").value.trim();
            const errEl = document.getElementById("access-error");
            errEl.hidden = true;
            try {
              const res = await fetch("/api/system/access-login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ key })
              });
              if (res.ok) {
                window.location.href = "/";
              } else {
                const data = await res.json().catch(() => ({}));
                errEl.textContent = data.detail || "Geçersiz erişim kodu.";
                errEl.hidden = false;
              }
            } catch {
              errEl.textContent = "Sunucuya bağlanılamadı.";
              errEl.hidden = false;
            }
          });
        </script>
        """

    admin_block = ""
    if status.admin_configured:
        unlimited_block = ""
    if status.unlimited_configured:
        unlimited_block = """
        <div class="access-box">
          <p class="access-title">Süresiz erişim kodunuz varsa girin:</p>
          <form id="access-login-form" class="admin-form">
            <input id="access-key-input" type="text" placeholder="Erişim kodu" autocomplete="off" required />
            <button type="submit">Devam Et</button>
          </form>
          <p id="access-error" class="admin-error" hidden></p>
        </div>
        <script>
          document.getElementById("access-login-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const key = document.getElementById("access-key-input").value.trim();
            const errEl = document.getElementById("access-error");
            errEl.hidden = true;
            try {
              const res = await fetch("/api/system/access-login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ key })
              });
              if (res.ok) {
                window.location.href = "/";
              } else {
                const data = await res.json().catch(() => ({}));
                errEl.textContent = data.detail || "Geçersiz erişim kodu.";
                errEl.hidden = false;
              }
            } catch {
              errEl.textContent = "Sunucuya bağlanılamadı.";
              errEl.hidden = false;
            }
          });
        </script>
        """

    admin_block = """
        <details class="admin-box">
          <summary>Yönetici Girişi</summary>
          <form id="admin-login-form" class="admin-form">
            <input id="admin-key-input" type="password" placeholder="Yönetici şifresi" autocomplete="current-password" required />
            <button type="submit">Giriş Yap</button>
          </form>
          <p id="admin-error" class="admin-error" hidden></p>
        </details>
        <script>
          document.getElementById("admin-login-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const key = document.getElementById("admin-key-input").value.trim();
            const errEl = document.getElementById("admin-error");
            errEl.hidden = true;
            try {
              const res = await fetch("/api/system/admin-login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ key })
              });
              if (res.ok) {
                window.location.href = "/";
              } else {
                const data = await res.json().catch(() => ({}));
                errEl.textContent = data.detail || "Geçersiz yönetici şifresi.";
                errEl.hidden = false;
              }
            } catch {
              errEl.textContent = "Sunucuya bağlanılamadı.";
              errEl.hidden = false;
            }
          });
        </script>
        """

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Kullanım Süresi Doldu — TBDY 2018 CAD</title>
  <style>
    :root {{
      --bg: #060a13;
      --panel: #0f172a;
      --border: #24324a;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --danger: #f87171;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      min-height: 100dvh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      background: radial-gradient(circle at top, #13203b 0%, var(--bg) 65%);
      color: var(--text);
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    }}
    .card {{
      width: 100%;
      max-width: 460px;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 28px 24px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
    }}
    .badge {{
      display: inline-block;
      background: rgba(248, 113, 113, 0.14);
      color: var(--danger);
      border: 1px solid rgba(248, 113, 113, 0.35);
      border-radius: 999px;
      padding: 5px 12px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
      margin-bottom: 14px;
    }}
    h1 {{
      font-size: 21px;
      margin-bottom: 10px;
    }}
    p.desc {{
      color: #cbd5e1;
      font-size: 14px;
      line-height: 1.55;
      margin-bottom: 12px;
    }}
    p.meta {{
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 18px;
    }}
    .access-box {{
      margin-top: 16px;
      padding: 14px;
      background: rgba(56, 189, 248, 0.06);
      border: 1px solid var(--border);
      border-radius: 10px;
      text-align: left;
    }}
    .access-title {{
      font-size: 12.5px;
      color: #cbd5e1;
      margin-bottom: 4px;
    }}
    .admin-box {{
      margin-top: 18px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      text-align: left;
    }}
    .admin-box summary {{
      cursor: pointer;
      color: var(--muted);
      font-size: 12.5px;
      user-select: none;
    }}
    .admin-box summary:hover {{ color: var(--accent); }}
    .admin-form {{
      display: flex;
      gap: 8px;
      margin-top: 10px;
    }}
    .admin-form input {{
      flex: 1;
      background: #0b1220;
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 8px 10px;
      color: var(--text);
      font-size: 13px;
    }}
    .admin-form button {{
      background: #0284c7;
      border: 1px solid var(--accent);
      color: #ffffff;
      font-weight: 700;
      font-size: 12.5px;
      padding: 8px 14px;
      border-radius: 7px;
      cursor: pointer;
    }}
    .admin-error {{
      margin-top: 8px;
      color: var(--danger);
      font-size: 12px;
    }}
  </style>
</head>
<body>
  <main class="card">
    <span class="badge">ERİŞİM SÜRESİ DOLDU</span>
    <h1>TBDY 2018 &amp; TS 500 Betonarme CAD</h1>
    <p class="desc">{safe_msg}</p>
    {expires_label}
    {unlimited_block}
    {admin_block}
  </main>
</body>
</html>"""
