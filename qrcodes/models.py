"""QR code generation history."""
from django.conf import settings
from django.db import models


class QRCodeHistory(models.Model):
    """One row per generated QR code."""

    payload_type = models.CharField(max_length=20, db_index=True)
    content = models.TextField()                 # the encoded QR string
    input = models.JSONField(default=dict)       # raw field values
    options = models.JSONField(default=dict)     # styling options
    image_url = models.TextField(blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="qr_codes",
    )
    api_key = models.ForeignKey(
        "apikeys.APIKey", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="qr_codes",
    )
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=True)
    response_time_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "qr_history"
        ordering = ["-created_at"]
        verbose_name = "QR code"
        verbose_name_plural = "QR codes"

    def __str__(self) -> str:
        return f"{self.payload_type}: {self.content[:32]}"
