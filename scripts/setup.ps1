# ============================================================
# Barcode Cloud API — Windows bootstrap
# Creates venv, installs deps, creates DB, migrates, seeds.
# Run from project root:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# ============================================================
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> Creating virtual environment" -ForegroundColor Cyan
if (-not (Test-Path ".venv")) { py -m venv .venv }

$py = ".\.venv\Scripts\python.exe"
Write-Host "==> Installing dependencies" -ForegroundColor Cyan
& $py -m pip install --upgrade pip
& $py -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
  Write-Host "==> Creating .env from template" -ForegroundColor Cyan
  Copy-Item ".env.example" ".env"
}

Write-Host "==> Creating database (if missing)" -ForegroundColor Cyan
& $py manage.py create_database

Write-Host "==> Applying migrations" -ForegroundColor Cyan
& $py manage.py migrate

Write-Host "==> Seeding initial data (admin + demo)" -ForegroundColor Cyan
& $py manage.py seed_data --demo

Write-Host "==> Collecting static files" -ForegroundColor Cyan
& $py manage.py collectstatic --noinput

Write-Host "`nDone. Start the dev server with:" -ForegroundColor Green
Write-Host "    .\.venv\Scripts\python.exe manage.py runserver" -ForegroundColor Yellow
Write-Host "Login at http://127.0.0.1:8000/login/  (admin / Admin@12345)" -ForegroundColor Yellow
