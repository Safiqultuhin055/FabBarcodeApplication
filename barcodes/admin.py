from django.contrib import admin

from .models import BarcodeHistory


@admin.register(BarcodeHistory)
class BarcodeHistoryAdmin(admin.ModelAdmin):
    list_display = ("barcode_type", "value", "user", "success", "response_time_ms", "created_at")
    list_filter = ("barcode_type", "success", "created_at")
    search_fields = ("value", "user__username")
    readonly_fields = [f.name for f in BarcodeHistory._meta.fields]
    date_hierarchy = "created_at"
