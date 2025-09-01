Write-Host "Starting Avondale Strata Portal..." -ForegroundColor Green
Write-Host ""
Write-Host "Using Python interpreter: C:\Users\rober\AppData\Local\Programs\Python\Python313\python.exe" -ForegroundColor Yellow
Write-Host ""

# Check if Flask is installed
try {
    & "C:\Users\rober\AppData\Local\Programs\Python\Python313\python.exe" -c "import flask" 2>$null
    Write-Host "Flask is installed!" -ForegroundColor Green
} catch {
    Write-Host "Flask not found! Installing dependencies first..." -ForegroundColor Red
    & "C:\Users\rober\AppData\Local\Programs\Python\Python313\python.exe" -m pip install -r requirements.txt
    Write-Host "Dependencies installed!" -ForegroundColor Green
}

Write-Host ""
Write-Host "Starting Flask application on port 5001..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Start the Flask app
& "C:\Users\rober\AppData\Local\Programs\Python\Python313\python.exe" app.py
