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

import hashlib
import hmac
import html
import os
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Request

TR_TZ = timezone(timedelta(hours=3))
ADMIN_COOKIE_NAME = "tbdy_admin_key"
UNLIMITED_COOKIE_NAME = "tbdy_access_key"
INVITE_COOKIE_NAME = "tbdy_invite_token"
DEFAULT_EXPIRED_MESSAGE = "Bu uygulamanın paylaşım / kullanım süresi dolmuştur."
_LOCKED_SENTINELS = {"locked", "kapali", "kapalı", "0", "closed"}

_TR_ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
_runtime_unlimited_entries: list[dict[str, str]] | None = None
_last_env_unlimited_raw: str | None = None


@dataclass(frozen=True)
class AccessStatus:
    enabled: bool
    expired: bool
    is_admin: bool
    is_unlimited: bool
    is_invite: bool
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
            "is_invite": self.is_invite,
            "expires_at": expires_tr.isoformat() if expires_tr else None,
            "expires_at_display": expires_tr.strftime("%d.%m.%Y %H:%M") if expires_tr else None,
            "remaining_seconds": self.remaining_seconds,
            "message": self.message,
            "admin_configured": self.admin_configured,
            "unlimited_configured": self.unlimited_configured,
        }


def parse_expires_at(raw: str | None) -> datetime | None:
    """ISO-8601, 'YYYY-MM-DD HH:MM', 'DD.MM.YYYY HH:MM' veya 'locked' değerini UTC datetime'a çevirir."""
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None
    if text.lower() in _LOCKED_SENTINELS:
        return datetime(2000, 1, 1, tzinfo=timezone.utc)
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    dt: datetime | None = None
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y"):
            try:
                dt = datetime.strptime(text, fmt)
                break
            except ValueError:
                continue
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TR_TZ)
    return dt.astimezone(timezone.utc)


def get_admin_key() -> str:
    return os.environ.get("ADMIN_ACCESS_KEY", "").strip()


def _parse_unlimited_raw(raw: str) -> list[dict[str, str]]:
    """'Ahmet:ahmet2026, ayse2026' biçimindeki listeyi [{label, key}] listesine çevirir."""
    if not raw.strip():
        return []
    parts = raw.replace("\n", ",").replace(";", ",").split(",")
    entries: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    for part in parts:
        item = part.strip()
        if not item:
            continue
        if ":" in item:
            label_part, key_part = item.split(":", 1)
            label = label_part.strip()
            key = key_part.strip()
        else:
            label = item
            key = item
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        entries.append({"label": label or key, "key": key})
    return entries


def format_unlimited_env_string(entries: list[dict[str, str]]) -> str:
    """Kişi listesini Render UNLIMITED_ACCESS_KEYS formatına çevirir."""
    chunks: list[str] = []
    for entry in entries:
        label = entry["label"].strip()
        key = entry["key"].strip()
        if label and label != key:
            chunks.append(f"{label}:{key}")
        else:
            chunks.append(key)
    return ",".join(chunks)


def get_unlimited_entries() -> list[dict[str, str]]:
    """Aktif süresiz erişim listesini döndürür; ortam değişkeni değiştiyse otomatik senkronlar."""
    global _runtime_unlimited_entries, _last_env_unlimited_raw
    raw = os.environ.get("UNLIMITED_ACCESS_KEYS", "")
    if _runtime_unlimited_entries is None or raw != _last_env_unlimited_raw:
        _last_env_unlimited_raw = raw
        _runtime_unlimited_entries = _parse_unlimited_raw(raw)
    return [dict(item) for item in _runtime_unlimited_entries]


def get_unlimited_keys() -> list[str]:
    return [entry["key"] for entry in get_unlimited_entries()]


def _slugify_key(label: str) -> str:
    ascii_text = label.translate(_TR_ASCII_MAP).lower()
    slug = re.sub(r"[^a-z0-9]+", "", ascii_text)[:12]
    suffix = secrets.token_hex(2)
    return f"{slug or 'ogrenci'}{suffix}"


def add_unlimited_entry(label: str, key: str | None = None) -> tuple[dict[str, str], list[dict[str, str]], str]:
    """Çalışan sunucuda anında yeni süresiz öğrenci ekler ve Render env değerini döndürür."""
    global _runtime_unlimited_entries
    entries = get_unlimited_entries()
    clean_label = re.sub(r"[,;:\r\n]+", " ", (label or "").strip()).strip()
    raw_key = (key or "").strip()
    if not raw_key:
        raw_key = _slugify_key(clean_label)
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", raw_key):
        raise ValueError("Erişim kodu 3-40 karakter olmalı ve yalnızca harf, rakam, '-' veya '_' içermelidir.")
    if any(e["key"] == raw_key for e in entries):
        raise ValueError("Bu erişim kodu zaten listede var.")

    new_entry = {"label": clean_label or raw_key, "key": raw_key}
    entries.append(new_entry)
    _runtime_unlimited_entries = entries
    return new_entry, [dict(e) for e in entries], format_unlimited_env_string(entries)


def remove_unlimited_entry(key: str) -> tuple[bool, list[dict[str, str]], str]:
    """Çalışan sunucudan bir öğrencinin süresiz kodunu anında kaldırır."""
    global _runtime_unlimited_entries
    target = (key or "").strip()
    entries = get_unlimited_entries()
    next_entries = [e for e in entries if e["key"] != target]
    removed = len(next_entries) != len(entries)
    _runtime_unlimited_entries = next_entries
    return removed, [dict(e) for e in next_entries], format_unlimited_env_string(next_entries)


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


def _sign_invite_exp(exp_ts: int, secret: str) -> str:
    msg = f"tbdy-invite:{exp_ts}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:32]


def create_invite_token(hours: float = 48.0, now_utc: datetime | None = None) -> tuple[str, datetime]:
    """ADMIN_ACCESS_KEY ile imzalanmış, belirtilen saat kadar geçerli davet kodu üretir."""
    secret = get_admin_key()
    if not secret:
        raise ValueError("Davet linki üretmek için ADMIN_ACCESS_KEY tanımlı olmalıdır.")
    now = now_utc or datetime.now(timezone.utc)
    exp_dt = now + timedelta(hours=hours)
    exp_ts = int(exp_dt.timestamp())
    sig = _sign_invite_exp(exp_ts, secret)
    return f"{exp_ts}.{sig}", datetime.fromtimestamp(exp_ts, tz=timezone.utc)


def verify_invite_token(token: str | None, now_utc: datetime | None = None) -> datetime | None:
    """İmzalı davet kodunu doğrular; geçerli ve süresi dolmamışsa bitiş UTC zamanını döndürür."""
    secret = get_admin_key()
    if not secret or not token or "." not in token:
        return None
    parts = token.strip().split(".", 1)
    if len(parts) != 2:
        return None
    exp_str, sig = parts
    try:
        exp_ts = int(exp_str)
    except ValueError:
        return None
    expected_sig = _sign_invite_exp(exp_ts, secret)
    if not hmac.compare_digest(sig, expected_sig):
        return None
    exp_dt = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
    now = now_utc or datetime.now(timezone.utc)
    if exp_dt <= now:
        return None
    return exp_dt


def get_invite_expiry(request: Request, now_utc: datetime | None = None) -> datetime | None:
    """İstekte geçerli imzalı davet çerezi, başlığı veya sorgu parametresi varsa bitiş zamanını döndürür."""
    if not get_admin_key():
        return None
    for candidate in (
        request.cookies.get(INVITE_COOKIE_NAME),
        request.headers.get("X-Invite-Token"),
        request.query_params.get("invite"),
    ):
        exp_dt = verify_invite_token(candidate, now_utc=now_utc)
        if exp_dt is not None:
            return exp_dt
    return None


def get_access_status(request: Request, now_utc: datetime | None = None) -> AccessStatus:
    """Geçerli istek için süre sınırı, davet linki, süresiz kod ve yönetici durumunu hesaplar."""
    now = now_utc or datetime.now(timezone.utc)
    expires_utc = parse_expires_at(os.environ.get("ACCESS_EXPIRES_AT"))
    admin_configured = bool(get_admin_key())
    unlimited_configured = bool(get_unlimited_keys())
    is_admin = is_admin_request(request)
    is_unlimited = is_unlimited_request(request)
    invite_exp = get_invite_expiry(request, now_utc=now)
    is_invite = invite_exp is not None
    message = os.environ.get("ACCESS_EXPIRED_MESSAGE", "").strip() or DEFAULT_EXPIRED_MESSAGE

    if is_invite and not is_admin and not is_unlimited:
        remaining = max(0, int((invite_exp - now).total_seconds()))
        return AccessStatus(
            enabled=True,
            expired=False,
            is_admin=False,
            is_unlimited=False,
            is_invite=True,
            expires_at=invite_exp,
            remaining_seconds=remaining,
            message=message,
            admin_configured=admin_configured,
            unlimited_configured=unlimited_configured,
        )

    if expires_utc is None:
        return AccessStatus(
            enabled=False,
            expired=False,
            is_admin=is_admin,
            is_unlimited=is_unlimited,
            is_invite=is_invite,
            expires_at=None,
            remaining_seconds=None,
            message=message,
            admin_configured=admin_configured,
            unlimited_configured=unlimited_configured,
        )

    delta_sec = int((expires_utc - now).total_seconds())
    raw_expired = delta_sec <= 0
    remaining = max(0, delta_sec)

    return AccessStatus(
        enabled=True,
        expired=raw_expired and not is_admin and not is_unlimited and not is_invite,
        is_admin=is_admin,
        is_unlimited=is_unlimited,
        is_invite=is_invite,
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
