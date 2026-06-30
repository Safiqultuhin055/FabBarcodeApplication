# Installation Guide

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.13+ | `py --version` |
| Microsoft SQL Server | LocalDB, Express, or full. *(or set `DB_ENGINE=sqlite`)* |
| ODBC Driver 17/18 for SQL Server | [Download](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) |
| Git | optional |

## 1. Get the code & create a virtual environment

```powershell
cd "FabBarcodeApplication"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 2. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 3. Configure environment

```powershell
copy .env.example .env
```
Edit `.env`:
- **LocalDB + Windows Auth (default):** leave `DB_HOST=(localdb)\MSSQLLocalDB`,
  `DB_TRUSTED_CONNECTION=yes`.
- **SQL Server with login:** set `DB_HOST`, `DB_USER`, `DB_PASSWORD`,
  `DB_TRUSTED_CONNECTION=no`.
- **No SQL Server:** set `DB_ENGINE=sqlite`.
- Set a strong `SECRET_KEY`.

## 4. Create the database & schema

```powershell
python manage.py create_database   # creates BarcodeAPI if missing (SQL Server)
python manage.py migrate
```

## 5. Seed an admin user (and optional demo data)

```powershell
python manage.py seed_data --demo
```
Creates `admin / Admin@12345` (override via `ADMIN_*` env vars) plus a default
API key and 120 demo records.

## 6. Collect static & run

```powershell
python manage.py collectstatic --noinput
python manage.py runserver
```

Visit:
- Dashboard: <http://127.0.0.1:8000/login/>
- Swagger:   <http://127.0.0.1:8000/api/docs/>
- Admin:     <http://127.0.0.1:8000/admin/>

## One-shot bootstrap (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `Can't open lib 'ODBC Driver 17...'` | Install the ODBC driver, or set `DB_DRIVER` to the installed version (e.g. `ODBC Driver 18 for SQL Server`). |
| `Login failed` / cannot connect | Verify `DB_HOST`/auth. For LocalDB run `sqllocaldb start MSSQLLocalDB`. |
| Want to skip SQL Server | `DB_ENGINE=sqlite` in `.env`. |
| ODBC 18 TLS errors | Driver options already include `TrustServerCertificate=yes`. |
