"""API key model — hashed at rest, shown in full only once at creation."""
import hashlib
import secrets

from django.conf import settings
from django.db import models

KEY_PREFIX = "bca"


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class APIKey(models.Model):
    name = models.CharField(max_length=120)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_keys"
    )
    # Lookup helpers: prefix is the public, searchable portion.
    prefix = models.CharField(max_length=12, db_index=True, unique=True)
    hashed_key = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    rate_limit_per_min = models.PositiveIntegerField(default=1000)
    last_used_at = models.DateTimeField(null=True, blank=True)
    request_count = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "api_key"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.masked})"

    @property
    def masked(self) -> str:
        return f"{KEY_PREFIX}_{self.prefix}_{'•' * 8}"

    @classmethod
    def generate(cls, *, name: str, owner, rate_limit_per_min: int = 1000):
        """Create a key and return (instance, raw_key). Raw shown once."""
        secret = secrets.token_urlsafe(32)
        prefix = secrets.token_hex(4)  # 8 hex chars
        raw = f"{KEY_PREFIX}_{prefix}_{secret}"
        instance = cls.objects.create(
            name=name,
            owner=owner,
            prefix=prefix,
            hashed_key=hash_key(raw),
            rate_limit_per_min=rate_limit_per_min,
        )
        return instance, raw

    @classmethod
    def resolve(cls, raw: str):
        """Return the active APIKey matching a raw key, or None."""
        if not raw or raw.count("_") < 2:
            return None
        try:
            _, prefix, _ = raw.split("_", 2)
        except ValueError:
            return None
        candidate = cls.objects.filter(prefix=prefix, is_active=True).first()
        if candidate and secrets.compare_digest(candidate.hashed_key, hash_key(raw)):
            return candidate
        return None
