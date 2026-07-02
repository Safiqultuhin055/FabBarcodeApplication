"""Validation layer for QR generation.

Payload fields are passed flat (top-level) alongside styling options, so the
same shape works for both the JSON POST body and the image GET query string.
Per-type required-field checks + content build happen in ``validate``.
"""
from rest_framework import serializers

from .engine import GRADIENTS, IMAGE_TYPES, MODULE_STYLES
from .models import QRCodeHistory
from .payloads import build_content, resolve_qr_type, type_keys

HEX_RE = r"^#?[0-9A-Fa-f]{6}$"
CONTENT_MAX = 2953  # QR byte capacity ceiling (version 40, ECC L)


class QRGenerateSerializer(serializers.Serializer):
    type = serializers.CharField(default="url")
    ecc = serializers.ChoiceField(choices=["L", "M", "Q", "H"], default="M")
    scale = serializers.IntegerField(default=8, min_value=1, max_value=40)
    border = serializers.IntegerField(default=4, min_value=0, max_value=20)
    fg_color = serializers.RegexField(HEX_RE, default="000000")
    bg_color = serializers.RegexField(HEX_RE, default="FFFFFF")
    gradient_color = serializers.RegexField(HEX_RE, default="7C3AED")
    module_style = serializers.ChoiceField(choices=list(MODULE_STYLES), default="square")
    gradient = serializers.ChoiceField(choices=list(GRADIENTS), default="none")
    image_type = serializers.ChoiceField(choices=list(IMAGE_TYPES.keys()), default="png")

    def validate_type(self, value):
        if resolve_qr_type(value) is None:
            raise serializers.ValidationError(
                f"Unknown type. Allowed: {', '.join(type_keys())}"
            )
        return value.lower()

    def validate(self, attrs):
        qtype = resolve_qr_type(attrs["type"])
        raw = self.initial_data
        fields = {f.name: (raw.get(f.name) if hasattr(raw, "get") else None)
                  for f in qtype.fields}

        missing = [f.label for f in qtype.fields
                   if f.required and not str(fields.get(f.name) or "").strip()]
        if missing:
            raise serializers.ValidationError(
                {"fields": f"Required for {qtype.label}: {', '.join(missing)}"}
            )
        try:
            content = build_content(qtype.key, fields)
        except Exception as exc:  # noqa: BLE001
            raise serializers.ValidationError({"fields": str(exc)}) from exc

        if not content:
            raise serializers.ValidationError({"fields": "Nothing to encode."})
        if len(content.encode("utf-8")) > CONTENT_MAX:
            raise serializers.ValidationError(
                {"fields": f"Content too long for a QR code (max {CONTENT_MAX} bytes)."}
            )

        attrs["content"] = content
        attrs["input"] = {k: v for k, v in fields.items() if v not in (None, "")}
        return attrs


class QRHistorySerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = QRCodeHistory
        fields = [
            "id", "payload_type", "content", "input", "options", "image_url",
            "user_username", "client_ip", "success", "response_time_ms", "created_at",
        ]
