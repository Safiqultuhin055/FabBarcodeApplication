"""DRF authentication backend for API keys (header: X-API-Key)."""
from django.utils import timezone
from rest_framework import authentication, exceptions

from .models import APIKey

API_KEY_HEADER = "HTTP_X_API_KEY"


class APIKeyAuthentication(authentication.BaseAuthentication):
    """Authenticate requests carrying a valid `X-API-Key` header.

    On success returns (owner_user, api_key_instance) so views see a real
    user and `request.auth` is the APIKey (used by logging + throttling).
    Absent header -> returns None so other authenticators (JWT) can run.
    """

    def authenticate(self, request):
        raw = request.META.get(API_KEY_HEADER) or request.GET.get("api_key")
        if not raw:
            return None

        key = APIKey.resolve(raw)
        if key is None:
            raise exceptions.AuthenticationFailed("Invalid or inactive API key.")
        if not key.owner.is_active:
            raise exceptions.AuthenticationFailed("API key owner is disabled.")

        # Touch usage counters (best-effort, no exception bubbling).
        APIKey.objects.filter(pk=key.pk).update(
            last_used_at=timezone.now(), request_count=key.request_count + 1
        )
        return (key.owner, key)

    def authenticate_header(self, request):
        return "X-API-Key"
