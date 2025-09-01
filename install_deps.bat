@echo off
echo Installing Python dependencies for Avondale Strata Portal...
echo.
echo This will install Flask and other required packages
echo.

echo Installing Flask and dependencies...
py -m pip install -r requirements.txt

echo.
echo Dependencies installed! Now you can run the app.
echo.
pause
