from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("session-token/", views.session_token, name="session-token"),
    path("", views.home, name="home"),
    path("generate/", views.generate, name="generate"),
    path("qr/", views.qr, name="qr"),
    path("qr-playground/", views.qr_playground, name="qr_playground"),
    path("qr-history/", views.qr_history, name="qr_history"),
    path("qr-analytics/", views.qr_analytics, name="qr_analytics"),
    path("history/", views.history, name="history"),
    path("analytics/", views.analytics, name="analytics"),
    path("playground/", views.playground, name="playground"),
    path("users/", views.users, name="users"),
    path("api-keys/", views.apikeys, name="apikeys"),
    path("logs/", views.logs, name="logs"),
    path("error-logs/", views.errors, name="errors"),
    path("activity/", views.activity, name="activity"),
    path("docs/", views.docs, name="docs"),
    path("settings/", views.settings_page, name="settings"),
    path("profile/", views.profile, name="profile"),
]
