from django.contrib import admin

from .models import QRCodeHistory


@admin.register(QRCodeHistory)
class QRCodeHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "payload_type", "short_content", "user", "success", "created_at")
    list_filter = ("payload_type", "success")
    search_fields = ("content",)
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    @admin.display(description="content")
    def short_content(self, obj):
        return obj.content[:48]
