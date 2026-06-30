from rest_framework import serializers

from .models import APIKey


class APIKeySerializer(serializers.ModelSerializer):
    masked = serializers.CharField(read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = APIKey
        fields = [
            "id", "name", "owner", "owner_username", "prefix", "masked",
            "is_active", "rate_limit_per_min", "request_count",
            "last_used_at", "created_at", "revoked_at",
        ]
        read_only_fields = [
            "id", "owner", "prefix", "masked", "request_count",
            "last_used_at", "created_at", "revoked_at",
        ]


class APIKeyCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    rate_limit_per_min = serializers.IntegerField(default=1000, min_value=1, max_value=100000)
