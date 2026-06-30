from django.contrib import admin

from .models import APIKey


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "masked", "is_active", "request_count", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "prefix", "owner__username")
    readonly_fields = ("prefix", "hashed_key", "request_count", "last_used_at", "created_at")
