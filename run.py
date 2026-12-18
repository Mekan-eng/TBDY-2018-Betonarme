"""TBDY 2018 & TS 500 Betonarme Çizim Uygulaması — Başlatıcı (Yerel & Bulut uyumlu)."""

from __future__ import annotations

import argparse
import os
import socket
import uvicorn

from core.dxf_engine import find_oda_converter


def _get_lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return None


def main() -> None:
    env_port = int(os.environ.get("PORT", "8000"))
    env_host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")

    parser = argparse.ArgumentParser(
        description="TBDY 2018 & TS 500 Betonarme Çizim Uygulaması sunucusu"
    )
    parser.add_argument("--host", default=env_host, help="Dinlenecek adres (varsayılan: 127.0.0.1, bulutta 0.0.0.0)")
    parser.add_argument("--port", type=int, default=env_port, help="Port numarası (varsayılan: 8000 veya $PORT)")
    parser.add_argument("--reload", action="store_true", help="Geliştirme modu (otomatik yeniden yükleme)")
    args = parser.parse_args()

    oda_path = find_oda_converter()
    oda_status = f"BULUNDU ({oda_path})" if oda_path else "BULUNAMADI (yalnızca DXF/PDF etkin)"
    lan_ip = _get_lan_ip() if args.host == "0.0.0.0" else None

    print("=" * 64)
    print("  TBDY 2018 & TS 500 Betonarme Çizim Uygulaması")
    print(f"  Bilgisayar : http://127.0.0.1:{args.port}")
    if lan_ip:
        print(f"  Telefon/Ağ : http://{lan_ip}:{args.port}  (Aynı Wi-Fi)")
    print(f"  ODA        : {oda_status}")
    print("=" * 64)

    uvicorn.run(
        "backend.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
