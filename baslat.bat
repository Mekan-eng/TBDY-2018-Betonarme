@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ================================================================
echo   TBDY 2018 ^& TS 500 Betonarme Cizim Uygulamasi Baslatiliyor
echo ================================================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Sanal ortam ^(.venv^) olusturuluyor...
    python -m venv .venv
    if errorlevel 1 (
        echo HATA: Python bulunamadi. Lutfen Python 3.10+ kurun.
        pause
        exit /b 1
    )
    echo [2/2] Gerekli kutuphaneler yukleniyor...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

start "" "http://127.0.0.1:8000"
".venv\Scripts\python.exe" run.py --host 0.0.0.0 --port 8000
pause
