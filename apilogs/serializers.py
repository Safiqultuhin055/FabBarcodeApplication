from rest_framework import serializers

from .models import ActivityLog, ApiLog


class ApiLogSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True, default=None)
    is_error = serializers.BooleanField(read_only=True)

    class Meta:
        model = ApiLog
        fields = [
            "id", "method", "path", "query_string", "status_code",
            "response_time_ms", "client_ip", "user_agent", "user_username",
            "barcode_type", "barcode_value", "success", "is_error", "created_at",
        ]


class ActivityLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default=None)

    class Meta:
        model = ActivityLog
        fields = ["id", "actor_username", "action", "target", "detail",
                  "client_ip", "created_at"]
