"""Validation layer for barcode generation."""
from rest_framework import serializers

from .models import BarcodeHistory
from .provider import IMAGE_TYPES
from .types import type_keys

HEX_RE = r"^#?[0-9A-Fa-f]{6}$"


class GenerateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=512, help_text="Barcode data/value")
    type = serializers.CharField(max_length=40, default="Code128")
    width = serializers.IntegerField(default=300, min_value=20, max_value=4000)
    height = serializers.IntegerField(default=100, min_value=20, max_value=4000)
    scale = serializers.IntegerField(default=2, min_value=1, max_value=12)
    rotation = serializers.ChoiceField(choices=[0, 90, 180, 270], default=0)
    margin = serializers.IntegerField(default=0, min_value=0, max_value=200)
    fg_color = serializers.RegexField(HEX_RE, default="000000")
    bg_color = serializers.RegexField(HEX_RE, default="FFFFFF")
    font_size = serializers.IntegerField(default=10, min_value=4, max_value=72)
    show_text = serializers.BooleanField(default=True)
    image_type = serializers.ChoiceField(choices=list(IMAGE_TYPES.keys()), default="png")

    def validate_type(self, value):
        from .types import resolve_type

        if resolve_type(value) is None:
            raise serializers.ValidationError(
                f"Unsupported type. Allowed: {', '.join(type_keys())}"
            )
        return value


class BarcodeHistorySerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = BarcodeHistory
        fields = [
            "id", "value", "barcode_type", "image_url", "options",
            "user_username", "client_ip", "success", "response_time_ms", "created_at",
        ]
