@echo off
echo Reinitializing Avondale Strata Portal Database...
echo.
echo This will DROP ALL EXISTING DATA and recreate the database with sample contacts.
echo.
set /p confirm="Are you sure you want to continue? (y/N): "
if /i "%confirm%"=="y" (
    echo.
    echo Running database reinitialization...
    py reinit_db.py
    echo.
    echo Database reinitialization complete!
    echo.
    pause
) else (
    echo.
    echo Operation cancelled.
    pause
)
