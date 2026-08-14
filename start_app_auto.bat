@echo off
title Avondale Strata Portal
cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

if not exist ".env" (
    echo .env not found — run setup_portal.bat first.
    pause
    exit /b 1
)

echo Starting Avondale Strata Portal at http://127.0.0.1:5001
echo Press Ctrl+C to stop.
echo.
python app.py
