"""
Production WSGI server for Windows (no Gunicorn on Windows).

    set DJANGO_SETTINGS_MODULE=barcode_cloud.settings.prod
    python scripts/serve_waitress.py

Serves on 0.0.0.0:8000 by default (override with HOST/PORT env vars).
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "barcode_cloud.settings.prod")

from waitress import serve  # noqa: E402

from barcode_cloud.wsgi import application  # noqa: E402

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    threads = int(os.environ.get("WAITRESS_THREADS", "8"))
    print(f"Serving Barcode Cloud API on http://{host}:{port} (waitress, {threads} threads)")
    serve(application, host=host, port=port, threads=threads)
