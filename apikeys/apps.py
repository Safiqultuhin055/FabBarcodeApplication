from django.apps import AppConfig


class ApikeysConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apikeys"
    verbose_name = "API Keys"

    def ready(self):
        # Register the drf-spectacular auth extension.
        from . import schema  # noqa: F401
