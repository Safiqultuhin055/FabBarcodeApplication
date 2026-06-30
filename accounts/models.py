"""Accounts domain: custom User with role-based access."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Administrator"
    DEVELOPER = "developer", "Developer"
    VIEWER = "viewer", "Viewer"


class User(AbstractUser):
    """Application user. Role drives authorization across the API & dashboard."""

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.VIEWER, db_index=True
    )
    full_name = models.CharField(max_length=150, blank=True)
    company = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    avatar_color = models.CharField(max_length=7, default="#2563eb")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auth_app_user"
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return self.username

    def save(self, *args, **kwargs):
        # Keep Django's staff/superuser flags aligned with the admin role.
        if self.role == Role.ADMIN:
            self.is_staff = True
        super().save(*args, **kwargs)

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN or self.is_superuser

    @property
    def is_developer(self) -> bool:
        return self.role == Role.DEVELOPER

    @property
    def is_viewer(self) -> bool:
        return self.role == Role.VIEWER

    @property
    def display_name(self) -> str:
        return self.full_name or self.get_full_name() or self.username

    @property
    def initials(self) -> str:
        base = self.display_name.strip()
        parts = base.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return base[:2].upper() if base else "U"
