"""Barcode generation history."""
from django.conf import settings
from django.db import models


class BarcodeHistory(models.Model):
    value = models.CharField(max_length=512)
    barcode_type = models.CharField(max_length=40, db_index=True)
    image_url = models.URLField(max_length=2048)
    api_url = models.URLField(max_length=2048, blank=True)
    options = models.JSONField(default=dict, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True, on_delete=models.SET_NULL, related_name="barcodes",
    )
    api_key = models.ForeignKey(
        "apikeys.APIKey",
        null=True, blank=True, on_delete=models.SET_NULL, related_name="barcodes",
    )
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=True)
    response_time_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "barcode_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["barcode_type", "created_at"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.barcode_type}:{self.value}"
