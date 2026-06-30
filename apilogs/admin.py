from django.contrib import admin

from .models import ActivityLog, ApiLog


@admin.register(ApiLog)
class ApiLogAdmin(admin.ModelAdmin):
    list_display = ("method", "path", "status_code", "response_time_ms",
                    "user", "client_ip", "created_at")
    list_filter = ("method", "success", "status_code", "created_at")
    search_fields = ("path", "client_ip", "user__username", "barcode_value")
    date_hierarchy = "created_at"


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "target", "client_ip", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("action", "target", "actor__username")
    date_hierarchy = "created_at"
