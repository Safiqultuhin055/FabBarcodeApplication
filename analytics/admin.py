from django.contrib import admin

from .models import DailyTypeUsage, DailyUsage


@admin.register(DailyUsage)
class DailyUsageAdmin(admin.ModelAdmin):
    list_display = ("date", "total_calls", "success_calls", "failure_calls",
                    "avg_response_ms", "success_rate", "updated_at")
    ordering = ("-date",)
    date_hierarchy = "date"


@admin.register(DailyTypeUsage)
class DailyTypeUsageAdmin(admin.ModelAdmin):
    list_display = ("date", "barcode_type", "count")
    list_filter = ("barcode_type",)
    ordering = ("-date", "-count")
