"""Paylaşım süresi (ACCESS_EXPIRES_AT) ve yönetici erişimi testleri."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from backend.access_control import TR_TZ, parse_expires_at
from backend.main import app


def test_parse_expires_at_defaults_to_turkey_timezone():
    dt = parse_expires_at("2026-12-21 23:59")
    assert dt is not None
    assert dt == datetime(2026, 12, 21, 20, 59, tzinfo=timezone.utc)
    assert dt.astimezone(TR_TZ).hour == 23


def test_unlimited_when_env_not_set(monkeypatch):
    monkeypatch.delenv("ACCESS_EXPIRES_AT", raising=False)
    monkeypatch.delenv("ADMIN_ACCESS_KEY", raising=False)

    client = TestClient(app)
    status = client.get("/api/system/access-status")
    assert status.status_code == 200
    body = status.json()
    assert body["enabled"] is False
    assert body["expired"] is False

    assert client.get("/").status_code == 200
    assert client.post("/api/preview/beam", json={}).status_code == 200


def test_active_future_expiration_allows_access(monkeypatch):
    future = (datetime.now(TR_TZ) + timedelta(days=2)).strftime("%Y-%m-%d %H:%M")
    monkeypatch.setenv("ACCESS_EXPIRES_AT", future)
    monkeypatch.delenv("ADMIN_ACCESS_KEY", raising=False)

    client = TestClient(app)
    status = client.get("/api/system/access-status")
    assert status.status_code == 200
    body = status.json()
    assert body["enabled"] is True
    assert body["expired"] is False
    assert body["remaining_seconds"] > 0

    assert client.get("/").status_code == 200
    assert client.post("/api/preview/beam", json={}).status_code == 200


def test_expired_blocks_ui_and_api_but_keeps_health(monkeypatch):
    past = (datetime.now(TR_TZ) - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
    monkeypatch.setenv("ACCESS_EXPIRES_AT", past)
    monkeypatch.setenv("ACCESS_EXPIRED_MESSAGE", "2 günlük deneme süresi bitti.")
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "gizli123")

    client = TestClient(app)

    # Sağlık kontrolü her zaman açık olmalı (Render health check)
    assert client.get("/health").status_code == 200

    # Ana sayfa 403 HTML kilit ekranı döner
    home = client.get("/")
    assert home.status_code == 403
    assert "ERİŞİM SÜRESİ DOLDU" in home.text
    assert "2 günlük deneme süresi bitti." in home.text
    assert "Yönetici Girişi" in home.text

    # API uç noktaları 403 JSON döner
    prev = client.post("/api/preview/beam", json={})
    assert prev.status_code == 403
    assert prev.json()["expired"] is True

    exp = client.post("/api/export/beam/pdf", json={})
    assert exp.status_code == 403
    assert exp.json()["expired"] is True


def test_admin_bypass_via_login_and_query_param(monkeypatch):
    past = (datetime.now(TR_TZ) - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
    monkeypatch.setenv("ACCESS_EXPIRES_AT", past)
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "super-secret")

    client = TestClient(app)

    # Yanlış şifre reddedilir
    bad = client.post("/api/system/admin-login", json={"key": "yanlis"})
    assert bad.status_code == 401

    # Doğru şifre ile giriş çerezi ayarlanır
    ok = client.post("/api/system/admin-login", json={"key": "super-secret"})
    assert ok.status_code == 200
    assert ok.json()["is_admin"] is True

    # Süre dolmuş olsa bile yönetici erişebilir
    assert client.get("/").status_code == 200
    assert client.post("/api/preview/beam", json={}).status_code == 200
    status = client.get("/api/system/access-status").json()
    assert status["is_admin"] is True
    assert status["expired"] is False

    # Çıkış yapınca tekrar kilitlenir
    client.post("/api/system/admin-logout")
    assert client.get("/").status_code == 403

    # /?admin_key=... ile giriş de çalışır ve çerez bırakır
    redir = client.get("/?admin_key=super-secret", follow_redirects=False)
    assert redir.status_code == 302
    assert redir.headers["location"] == "/"
    assert client.get("/").status_code == 200


def test_unlimited_student_keys_and_individual_revocation(monkeypatch):
    past = (datetime.now(TR_TZ) - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
    monkeypatch.setenv("ACCESS_EXPIRES_AT", past)
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "patron-sifre")
    monkeypatch.setenv("UNLIMITED_ACCESS_KEYS", "ahmet2026, ayse2026")

    # Kilit ekranında süresiz kod kutusu görünür
    guest_client = TestClient(app)
    locked = guest_client.get("/")
    assert locked.status_code == 403
    assert "Süresiz erişim kodunuz varsa girin" in locked.text

    # Geçersiz kod reddedilir
    assert guest_client.post("/api/system/access-login", json={"key": "bilinmeyen"}).status_code == 401

    # Ahmet kendi linki (/?access_key=ahmet2026) ile süresiz girer
    ahmet_client = TestClient(app)
    redir = ahmet_client.get("/?access_key=ahmet2026", follow_redirects=False)
    assert redir.status_code == 302
    assert redir.headers["location"] == "/"
    assert ahmet_client.get("/").status_code == 200
    assert ahmet_client.post("/api/preview/beam", json={}).status_code == 200

    ahmet_status = ahmet_client.get("/api/system/access-status").json()
    assert ahmet_status["is_unlimited"] is True
    assert ahmet_status["is_admin"] is False
    assert ahmet_status["expired"] is False

    # Ayşe kilit ekranındaki formdan (POST /api/system/access-login) girer
    ayse_client = TestClient(app)
    ok = ayse_client.post("/api/system/access-login", json={"key": "ayse2026"})
    assert ok.status_code == 200
    assert ok.json()["is_unlimited"] is True
    assert ayse_client.get("/").status_code == 200

    # Sadece Ahmet listeden silinince Ahmet kilitlenir, Ayşe kullanmaya devam eder
    monkeypatch.setenv("UNLIMITED_ACCESS_KEYS", "ayse2026")
    assert ahmet_client.get("/").status_code == 403
    assert ahmet_client.post("/api/preview/beam", json={}).status_code == 403
    assert ayse_client.get("/").status_code == 200
    assert ayse_client.post("/api/preview/beam", json={}).status_code == 200
