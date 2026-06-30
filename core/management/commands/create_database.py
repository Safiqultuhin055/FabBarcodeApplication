"""
Create the SQL Server database if it does not already exist.

Connects to the `master` database using the same credentials configured for
the app and issues `CREATE DATABASE` when missing. Safe to run repeatedly.
No-op when DB_ENGINE=sqlite.
"""
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the configured SQL Server database if it does not exist."

    def handle(self, *args, **options):
        db = settings.DATABASES["default"]
        engine = db["ENGINE"]

        if engine != "mssql":
            self.stdout.write(self.style.WARNING(
                f"DB engine is '{engine}', not SQL Server — nothing to create."
            ))
            return

        try:
            import pyodbc
        except ImportError:
            self.stderr.write(self.style.ERROR("pyodbc not installed."))
            return

        name = db["NAME"]
        host = db["HOST"]
        opts = db.get("OPTIONS", {})
        driver = opts.get("driver", "ODBC Driver 17 for SQL Server")

        parts = [f"DRIVER={{{driver}}}", f"SERVER={host}", "DATABASE=master"]
        if opts.get("trusted_connection") == "yes":
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={db.get('USER','')}")
            parts.append(f"PWD={db.get('PASSWORD','')}")
        parts.append("TrustServerCertificate=yes")
        conn_str = ";".join(parts) + ";"

        self.stdout.write(f"Connecting to master on {host} ...")
        try:
            conn = pyodbc.connect(conn_str, autocommit=True)
        except Exception as exc:
            self.stderr.write(self.style.ERROR(f"Could not connect to SQL Server: {exc}"))
            self.stderr.write(self.style.WARNING(
                "Tip: set DB_ENGINE=sqlite in .env to run without SQL Server."
            ))
            return

        cursor = conn.cursor()
        cursor.execute("SELECT database_id FROM sys.databases WHERE name = ?", name)
        row = cursor.fetchone()
        if row:
            self.stdout.write(self.style.SUCCESS(f"Database '{name}' already exists."))
        else:
            cursor.execute(f"CREATE DATABASE [{name}]")
            self.stdout.write(self.style.SUCCESS(f"Database '{name}' created."))
        cursor.close()
        conn.close()
