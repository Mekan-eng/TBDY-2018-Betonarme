"""FastAPI ana uygulama girişi ve statik ön yüz sunumu."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.access_control import (
    ADMIN_COOKIE_NAME,
    INVITE_COOKIE_NAME,
    TR_TZ,
    UNLIMITED_COOKIE_NAME,
    add_unlimited_entry,
    create_invite_token,
    format_unlimited_env_string,
    get_access_status,
    get_unlimited_entries,
    is_admin_request,
    remove_unlimited_entry,
    render_expired_html,
    verify_admin_key,
    verify_invite_token,
    verify_unlimited_key,
)
from backend.routers.export import router as export_router
from backend.routers.preview import router as preview_router

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

_ACCESS_EXEMPT_PATHS = {
    "/health",
    "/api/system/access-status",
    "/api/system/access-login",
    "/api/system/access-logout",
    "/api/system/admin-login",
    "/api/system/admin-logout",
    "/access-logout",
    "/admin-logout",
}

app = FastAPI(
    title="TBDY 2018 & TS 500 Betonarme Çizim Uygulaması",
    description="Kiriş, Kolon, Döşeme, Perde ve Merdiven için canlı SVG önizleme, PDF, DXF ve DWG üretici.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _set_auth_cookie(response: Response, cookie_name: str, key: str, request: Request, days: int = 30) -> None:
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        key=cookie_name,
        value=key.strip(),
        max_age=60 * 60 * 24 * days,
        httponly=True,
        samesite="lax",
        secure=is_https,
    )


@app.middleware("http")
async def access_expiration_middleware(request: Request, call_next):
    path = request.url.path

    # Tarayıcıdan /?admin_key=... veya /?access_key=... ile girilirse çerezi kaydedip adresi temizle
    query_admin_key = request.query_params.get("admin_key")
    if request.method == "GET" and path == "/" and query_admin_key and verify_admin_key(query_admin_key):
        resp = RedirectResponse(url="/", status_code=302)
        _set_auth_cookie(resp, ADMIN_COOKIE_NAME, query_admin_key, request, days=30)
        return resp

    query_access_key = request.query_params.get("access_key")
    if request.method == "GET" and path == "/" and query_access_key and verify_unlimited_key(query_access_key):
        resp = RedirectResponse(url="/", status_code=302)
        _set_auth_cookie(resp, UNLIMITED_COOKIE_NAME, query_access_key, request, days=365)
        return resp

    query_invite = request.query_params.get("invite")
    if request.method == "GET" and path == "/" and query_invite:
        invite_exp = verify_invite_token(query_invite)
        if invite_exp is not None:
            remaining = max(60, int((invite_exp - datetime.now(timezone.utc)).total_seconds()))
            is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
            resp = RedirectResponse(url="/", status_code=302)
            resp.set_cookie(
                key=INVITE_COOKIE_NAME,
                value=query_invite.strip(),
                max_age=remaining,
                httponly=True,
                samesite="lax",
                secure=is_https,
            )
            return resp

    if path in _ACCESS_EXEMPT_PATHS or path.startswith("/static/"):
        return await call_next(request)

    status = get_access_status(request)
    if status.expired:
        if path.startswith("/api/"):
            return JSONResponse(
                status_code=403,
                content={
                    "detail": status.message,
                    "expired": True,
                    "expires_at": status.to_dict()["expires_at"],
                },
            )
        return HTMLResponse(content=render_expired_html(status), status_code=403)

    return await call_next(request)


app.include_router(preview_router)
app.include_router(export_router)

if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/system/access-status", tags=["Sistem"])
def access_status(request: Request) -> dict:
    """Paylaşım süresi ve yönetici oturumu bilgisini döndürür."""
    return get_access_status(request).to_dict()


@app.post("/api/system/access-login", tags=["Sistem"])
def access_login(request: Request, payload: dict = Body(default_factory=dict)) -> JSONResponse:
    """Seçili öğrenciler için süresiz erişim kodunu doğrular ve çerez yazar."""
    key = str(payload.get("key", "")).strip()
    if not verify_unlimited_key(key):
        raise HTTPException(status_code=401, detail="Geçersiz erişim kodu.")
    resp = JSONResponse({"ok": True, "is_unlimited": True})
    _set_auth_cookie(resp, UNLIMITED_COOKIE_NAME, key, request, days=365)
    return resp


@app.post("/api/system/access-logout", tags=["Sistem"])
def access_logout_api() -> JSONResponse:
    resp = JSONResponse({"ok": True, "is_unlimited": False})
    resp.delete_cookie(UNLIMITED_COOKIE_NAME)
    return resp


@app.get("/access-logout", include_in_schema=False)
def access_logout_page() -> RedirectResponse:
    resp = RedirectResponse(url="/", status_code=302)
    resp.delete_cookie(UNLIMITED_COOKIE_NAME)
    return resp


def _get_public_base_url(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}".rstrip("/")


@app.post("/api/system/create-invite", tags=["Sistem"])
def create_invite(request: Request, payload: dict = Body(default_factory=dict)) -> dict:
    """Yalnızca yönetici tarafından kullanılabilen, süreli imzalı davet linki üreticisi."""
    if not is_admin_request(request):
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gereklidir.")
    raw_hours = payload.get("hours", 48)
    try:
        hours = float(raw_hours)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Geçersiz saat değeri.") from exc
    if not (1 <= hours <= 720):
        raise HTTPException(status_code=422, detail="Süre 1 ile 720 saat (30 gün) arasında olmalıdır.")

    token, exp_dt = create_invite_token(hours=hours)
    base = _get_public_base_url(request)
    exp_tr = exp_dt.astimezone(TR_TZ)
    return {
        "token": token,
        "url": f"{base}/?invite={token}",
        "hours": hours,
        "expires_at": exp_tr.isoformat(),
        "expires_at_display": exp_tr.strftime("%d.%m.%Y %H:%M"),
    }


def _decorate_entries(entries: list[dict[str, str]], base_url: str) -> list[dict[str, str]]:
    return [
        {
            "label": e["label"],
            "key": e["key"],
            "url": f"{base_url}/?access_key={e['key']}",
        }
        for e in entries
    ]


@app.get("/api/system/admin/unlimited", tags=["Sistem"])
def list_unlimited_users(request: Request) -> dict:
    """Yönetici paneli için aktif süresiz erişim listesini döndürür."""
    if not is_admin_request(request):
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gereklidir.")
    entries = get_unlimited_entries()
    base = _get_public_base_url(request)
    return {
        "entries": _decorate_entries(entries, base),
        "env_value": format_unlimited_env_string(entries),
        "base_url": base,
    }


@app.post("/api/system/admin/unlimited", tags=["Sistem"])
def add_unlimited_user(request: Request, payload: dict = Body(default_factory=dict)) -> dict:
    """Yönetici panelinden yeni süresiz öğrenci ekler (anında aktif olur)."""
    if not is_admin_request(request):
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gereklidir.")
    label = str(payload.get("label", "")).strip()
    key = str(payload.get("key", "")).strip() or None
    if not label and not key:
        raise HTTPException(status_code=422, detail="En azından bir isim veya erişim kodu girmelisiniz.")
    try:
        added, entries, env_value = add_unlimited_entry(label=label, key=key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    base = _get_public_base_url(request)
    return {
        "added": {**added, "url": f"{base}/?access_key={added['key']}"},
        "entries": _decorate_entries(entries, base),
        "env_value": env_value,
        "base_url": base,
    }


@app.delete("/api/system/admin/unlimited/{key}", tags=["Sistem"])
def delete_unlimited_user(request: Request, key: str) -> dict:
    """Yönetici panelinden bir öğrencinin süresiz erişimini anında kaldırır."""
    if not is_admin_request(request):
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gereklidir.")
    removed, entries, env_value = remove_unlimited_entry(key)
    if not removed:
        raise HTTPException(status_code=404, detail="Belirtilen erişim kodu bulunamadı.")
    base = _get_public_base_url(request)
    return {
        "removed": True,
        "entries": _decorate_entries(entries, base),
        "env_value": env_value,
        "base_url": base,
    }


@app.post("/api/system/admin-login", tags=["Sistem"])
def admin_login(request: Request, payload: dict = Body(default_factory=dict)) -> JSONResponse:
    """Yönetici şifresini doğrular ve tarayıcıya güvenli erişim çerezi yazar."""
    key = str(payload.get("key", "")).strip()
    if not verify_admin_key(key):
        raise HTTPException(status_code=401, detail="Geçersiz yönetici şifresi.")
    resp = JSONResponse({"ok": True, "is_admin": True})
    _set_auth_cookie(resp, ADMIN_COOKIE_NAME, key, request, days=30)
    return resp


@app.post("/api/system/admin-logout", tags=["Sistem"])
def admin_logout_api() -> JSONResponse:
    resp = JSONResponse({"ok": True, "is_admin": False})
    resp.delete_cookie(ADMIN_COOKIE_NAME)
    return resp


@app.get("/admin-logout", include_in_schema=False)
def admin_logout_page() -> RedirectResponse:
    resp = RedirectResponse(url="/", status_code=302)
    resp.delete_cookie(ADMIN_COOKIE_NAME)
    return resp


@app.get("/health", tags=["Sistem"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
