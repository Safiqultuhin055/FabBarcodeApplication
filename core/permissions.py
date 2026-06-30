"""Role-based DRF permissions (Admin / Developer / Viewer)."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdmin(BasePermission):
    message = "Administrator role required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsDeveloperOrAdmin(BasePermission):
    message = "Developer or administrator role required."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_admin or u.is_developer))


class IsViewerReadOnly(BasePermission):
    """Viewers may read; developers/admins may write."""

    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return u.is_admin or u.is_developer
