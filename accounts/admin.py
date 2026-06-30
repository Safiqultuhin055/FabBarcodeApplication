from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "full_name", "company")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Barcode Cloud", {"fields": ("role", "full_name", "company", "phone", "avatar_color")}),
    )
