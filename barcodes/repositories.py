"""Barcode history data access."""
from django.db.models import Count

from core.repositories import BaseRepository

from .models import BarcodeHistory


class BarcodeHistoryRepository(BaseRepository[BarcodeHistory]):
    model = BarcodeHistory

    def recent(self, limit: int = 50):
        return self.model.objects.select_related("user", "api_key")[:limit]

    def for_user(self, user):
        return self.model.objects.filter(user=user)

    def top_types(self, limit: int = 5):
        return (
            self.model.objects.values("barcode_type")
            .annotate(count=Count("id"))
            .order_by("-count")[:limit]
        )

    def most_used_type(self):
        row = self.top_types(1)
        return row[0]["barcode_type"] if row else None
