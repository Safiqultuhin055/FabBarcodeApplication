"""API key data access."""
from core.repositories import BaseRepository

from .models import APIKey


class APIKeyRepository(BaseRepository[APIKey]):
    model = APIKey

    def for_owner(self, user):
        return self.model.objects.filter(owner=user)

    def active(self):
        return self.model.objects.filter(is_active=True)
