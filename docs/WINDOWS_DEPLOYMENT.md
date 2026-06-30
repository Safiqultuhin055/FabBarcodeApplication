# Windows Deployment Guide

Run Barcode Cloud API on Windows Server with **Waitress** (production WSGI server)
and SQL Server. For IIS reverse-proxy, see [IIS_DEPLOYMENT.md](IIS_DEPLOYMENT.md).

## 1. Prerequisites
- Windows Server 2019/2022 (or Windows 10/11)
- Python 3.13 (add to PATH)
- SQL Server (Express/Standard) or LocalDB
- ODBC Driver 17/18 for SQL Server

## 2. Install
```powershell
cd C:\inetpub\barcode-cloud
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```
Edit `.env`:
```
DJANGO_SETTINGS_MODULE=barcode_cloud.settings.prod
SECRET_KEY=<random-64-chars>
DEBUG=False
ALLOWED_HOSTS=barcode.yourcompany.com,localhost
CSRF_TRUSTED_ORIGINS=https://barcode.yourcompany.com
SECURE_SSL_REDIRECT=False        # set True if Waitress is behind HTTPS/IIS TLS
DB_ENGINE=mssql
DB_HOST=localhost\SQLEXPRESS
DB_TRUSTED_CONNECTION=yes
DB_DRIVER=ODBC Driver 18 for SQL Server
```

## 3. Database & static
```powershell
.\.venv\Scripts\python.exe manage.py create_database
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

## 4. Run with Waitress
```powershell
$env:DJANGO_SETTINGS_MODULE="barcode_cloud.settings.prod"
$env:PORT="8000"
.\.venv\Scripts\python.exe scripts\serve_waitress.py
```

## 5. Run as a Windows Service (NSSM)

[NSSM](https://nssm.cc/) turns the command into a managed service.

```powershell
# Install service
nssm install BarcodeCloudAPI "C:\inetpub\barcode-cloud\.venv\Scripts\python.exe" "C:\inetpub\barcode-cloud\scripts\serve_waitress.py"
nssm set BarcodeCloudAPI AppDirectory "C:\inetpub\barcode-cloud"
nssm set BarcodeCloudAPI AppEnvironmentExtra DJANGO_SETTINGS_MODULE=barcode_cloud.settings.prod PORT=8000
nssm set BarcodeCloudAPI Start SERVICE_AUTO_START
nssm start BarcodeCloudAPI
```
Logs: `nssm set BarcodeCloudAPI AppStdout C:\inetpub\barcode-cloud\logs\service.log`.

The app also writes rotating JSON logs to `logs\app.log` and `logs\error.log`.

## 6. SQL Server with Windows Authentication as a service
If using `DB_TRUSTED_CONNECTION=yes`, the service must run as an account that has
access to SQL Server. In NSSM set **Log on** to a domain/service account, or grant
the machine account `db_owner` on `BarcodeAPI`.

## 7. Firewall
```powershell
New-NetFirewallRule -DisplayName "Barcode Cloud API" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

## Health check
```powershell
Invoke-WebRequest http://localhost:8000/api/health | Select-Object -Expand Content
```
