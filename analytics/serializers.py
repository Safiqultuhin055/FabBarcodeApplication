"""Response serializers for the analytics API.

These document the JSON shapes in the OpenAPI schema (drf-spectacular) and
give the endpoints an explicit, validated contract instead of raw dicts.
"""
from rest_framework import serializers


class SummarySerializer(serializers.Serializer):
    success = serializers.BooleanField(default=True)
    total_api_calls = serializers.IntegerField()
    today_calls = serializers.IntegerField()
    monthly_calls = serializers.IntegerField()
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    most_used_type = serializers.CharField(allow_null=True)
    avg_response_time_ms = serializers.FloatField()
    success_rate = serializers.FloatField()
    failure_rate = serializers.FloatField()
    total_barcodes = serializers.IntegerField()
    today_growth = serializers.FloatField()
    monthly_growth = serializers.FloatField()


class TypeCountSerializer(serializers.Serializer):
    barcode_type = serializers.CharField()
    count = serializers.IntegerField()


class ConsumerCountSerializer(serializers.Serializer):
    user__username = serializers.CharField()
    count = serializers.IntegerField()


class StatusBreakdownSerializer(serializers.Serializer):
    success = serializers.IntegerField()
    failure = serializers.IntegerField()


class BreakdownSerializer(serializers.Serializer):
    success = serializers.BooleanField(default=True)
    top_types = TypeCountSerializer(many=True)
    top_consumers = ConsumerCountSerializer(many=True)
    status = StatusBreakdownSerializer()


class TimeseriesSerializer(serializers.Serializer):
    success = serializers.BooleanField(default=True)
    period = serializers.CharField()
    source = serializers.CharField()
    labels = serializers.ListField(child=serializers.CharField())
    total = serializers.ListField(child=serializers.IntegerField())
    success_series = serializers.ListField(child=serializers.IntegerField(), source="success")
    failure = serializers.ListField(child=serializers.IntegerField())


class HourlySerializer(serializers.Serializer):
    success = serializers.BooleanField(default=True)
    days = serializers.IntegerField()
    labels = serializers.ListField(child=serializers.CharField())
    counts = serializers.ListField(child=serializers.IntegerField())
