"""WSGI entrypoint for Barcode Cloud API."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "barcode_cloud.settings.prod")

application = get_wsgi_application()
