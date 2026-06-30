#!/usr/bin/env bash
# Barcode Cloud API — container entrypoint.
# Waits for SQL Server, creates the DB, migrates, optionally seeds, then runs CMD.
set -e

echo "==> Barcode Cloud API starting (settings=$DJANGO_SETTINGS_MODULE)"

# Wait for SQL Server to accept connections (max ~60s).
if [ "${DB_ENGINE:-mssql}" = "mssql" ]; then
  echo "==> Waiting for SQL Server at ${DB_HOST}..."
  for i in $(seq 1 30); do
    if python -c "import pyodbc,os,sys
drv=os.environ.get('DB_DRIVER','ODBC Driver 18 for SQL Server')
host=os.environ.get('DB_HOST','db'); usr=os.environ.get('DB_USER','sa'); pwd=os.environ.get('DB_PASSWORD','')
cs=f'DRIVER={{{drv}}};SERVER={host};DATABASE=master;UID={usr};PWD={pwd};TrustServerCertificate=yes;'
import pyodbc; pyodbc.connect(cs, timeout=3).close()
" 2>/dev/null; then
      echo '    SQL Server is up.'
      break
    fi
    echo "    ...retry $i"; sleep 2
  done
  echo "==> Ensuring database exists"
  python manage.py create_database || true
fi

echo "==> Applying migrations"
python manage.py migrate --noinput

if [ "${SEED_ON_START:-false}" = "true" ]; then
  echo "==> Seeding initial data"
  python manage.py seed_data --demo || true
fi

echo "==> Launching: $*"
exec "$@"
