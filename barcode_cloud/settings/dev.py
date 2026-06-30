"""Development settings."""
from .base import *  # noqa: F401,F403
from .base import env

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Browsable API + relaxed throttling are convenient locally.
INTERNAL_IPS = ["127.0.0.1"]

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Helpful console echo of the active database engine.
import logging  # noqa: E402

logging.getLogger("barcode_cloud").info(
    "DEV settings loaded (DB_ENGINE=%s)", env("DB_ENGINE", default="mssql")
)
