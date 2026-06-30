"""Auth routes: /api/auth/..."""
from django.urls import path

from .views import LoginView, MeView, RefreshView

urlpatterns = [
    path("login", LoginView.as_view(), name="auth-login"),
    path("refresh", RefreshView.as_view(), name="auth-refresh"),
    path("me", MeView.as_view({"get": "list", "patch": "partial_update_me"}), name="auth-me"),
    path("change-password",
         MeView.as_view({"post": "change_password"}), name="auth-change-password"),
]
