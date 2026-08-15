@echo off
echo Starting Avondale NW 3332 Strata Handbook...
echo.

REM Activate virtual environment and start Flask server
call .venv\Scripts\activate.bat
python app.py

pause
