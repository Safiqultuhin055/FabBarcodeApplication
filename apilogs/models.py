"""Audit & request logging models."""
from django.conf import settings
from django.db import models


class ApiLog(models.Model):
    """One row per API request (written asynchronously by middleware)."""

    method = models.CharField(max_length=10)
    path = models.CharField(max_length=255, db_index=True)
    query_string = models.CharField(max_length=512, blank=True)
    status_code = models.PositiveSmallIntegerField(db_index=True)
    response_time_ms = models.PositiveIntegerField(default=0)
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="api_logs",
    )
    api_key = models.ForeignKey(
        "apikeys.APIKey", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="api_logs",
    )
    barcode_type = models.CharField(max_length=40, null=True, blank=True, db_index=True)
    barcode_value = models.CharField(max_length=128, null=True, blank=True)
    success = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "api_log"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["success", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.method} {self.path} -> {self.status_code}"

    @property
    def is_error(self) -> bool:
        return self.status_code >= 400


class ActivityLog(models.Model):
    """High-level audit trail for the activity timeline."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="activities",
    )
    action = models.CharField(max_length=80)
    target = models.CharField(max_length=160, blank=True)
    detail = models.TextField(blank=True)
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "activity_log"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} by {self.actor_id}"

    @staticmethod
    def record(actor, action, target="", detail="", client_ip=None):
        try:
            ActivityLog.objects.create(
                actor=actor if getattr(actor, "is_authenticated", False) else None,
                action=action, target=target, detail=detail, client_ip=client_ip,
            )
        except Exception:  # pragma: no cover
            pass
