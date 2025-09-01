Write-Host "🔧 Fixing Avondale Strata Portal Database..." -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan

Write-Host "`nThis will create a fresh database with BobAdmin and sample contacts." -ForegroundColor Yellow
Write-Host "Press any key to continue..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

try {
    & python fix_and_setup.py
    Write-Host "`n✅ Database fix complete!" -ForegroundColor Green
} catch {
    Write-Host "`n❌ Error running fix script: $_" -ForegroundColor Red
}

Write-Host "`nPress any key to exit..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
