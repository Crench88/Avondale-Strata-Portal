@echo off
echo Fixing Avondale Strata Portal Database...
echo.
echo This will create a fresh database with BobAdmin and sample contacts.
echo.
pause
python fix_and_setup.py
echo.
echo Database fix complete! Press any key to exit.
pause
