@echo off
title Avondale Strata Portal — Setup
cd /d "%~dp0"
echo.
echo === Avondale Strata Portal setup ===
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo Python not found. Install Python 3.8+ from https://python.org and check "Add to PATH".
    pause
    exit /b 1
)

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

if not exist ".env" (
    echo Creating .env from .env.example...
    copy /Y .env.example .env
    echo.
    echo IMPORTANT: Edit .env and set MAIL_PASSWORD (Google app password for avondalestrata@gmail.com).
)

if not exist "avondale_strata.db" (
    echo Initializing database...
    python -c "from app import app, db; app.app_context().push(); db.create_all(); print('Database created.')"
)

echo.
echo Checking admin account...
python create_admin.py

echo.
echo === Setup complete ===
echo.
echo 1. Edit .env if you have not set MAIL_PASSWORD (for Send from portal email).
echo 2. Run start_app_auto.bat to start the portal.
echo 3. Open http://127.0.0.1:5001
echo    Login: BobAdmin / HappyDEV2025!  (change password after first login)
echo.
pause
