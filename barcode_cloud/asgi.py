"""ASGI entrypoint for Barcode Cloud API."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "barcode_cloud.settings.prod")

application = get_asgi_application()
