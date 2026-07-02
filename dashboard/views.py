"""Server-rendered dashboard pages (Bootstrap 5).

These pages are thin shells — data is loaded client-side from the JSON API
using the logged-in session, keeping a single source of truth (the API).
"""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from accounts.serializers import BrandedTokenObtainPairSerializer
from accounts.services import UserService
from apilogs.models import ActivityLog
from core.utils import get_client_ip


def _page(template, active, **ctx):
    base = {"active_nav": active}
    base.update(ctx)
    return template, base


# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        try:
            user = UserService().authenticate(username, password)
        except Exception as exc:  # noqa: BLE001
            messages.error(request, getattr(exc, "detail", "Invalid credentials."))
            return render(request, "auth/login.html", {"username": username})
        login(request, user)
        ActivityLog.record(user, "login", target=user.username, client_ip=get_client_ip(request))
        return redirect(request.GET.get("next") or "dashboard:home")
    return render(request, "auth/login.html", {})


def logout_view(request):
    if request.user.is_authenticated:
        ActivityLog.record(request.user, "logout", target=request.user.username,
                           client_ip=get_client_ip(request))
    logout(request)
    return redirect("dashboard:login")


# --------------------------------------------------------------------------
# Token bootstrap — hands the SPA-ish pages a JWT for API calls
# --------------------------------------------------------------------------
@login_required
def session_token(request):
    """Issue a JWT for the current session user (used by dashboard JS)."""
    from django.http import JsonResponse

    token = BrandedTokenObtainPairSerializer.get_token(request.user)
    return JsonResponse({
        "success": True,
        "access": str(token.access_token),
        "refresh": str(token),
    })


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
@login_required
def home(request):
    return render(request, "dashboard/home.html", {"active_nav": "dashboard"})


@login_required
def generate(request):
    return render(request, "dashboard/generate.html", {"active_nav": "generate"})


@login_required
def qr(request):
    return render(request, "dashboard/qr.html", {"active_nav": "qr"})


@login_required
def qr_playground(request):
    return render(request, "dashboard/qr_playground.html", {"active_nav": "qr_playground"})


@login_required
def qr_history(request):
    return render(request, "dashboard/qr_history.html", {"active_nav": "qr_history"})


@login_required
def qr_analytics(request):
    return render(request, "dashboard/qr_analytics.html", {"active_nav": "qr_analytics"})


@login_required
def history(request):
    return render(request, "dashboard/history.html", {"active_nav": "history"})


@login_required
def analytics(request):
    return render(request, "dashboard/analytics.html", {"active_nav": "analytics"})


@login_required
def playground(request):
    return render(request, "dashboard/playground.html", {"active_nav": "playground"})


@login_required
def users(request):
    if not request.user.is_admin:
        messages.warning(request, "Administrator access required.")
        return redirect("dashboard:home")
    return render(request, "dashboard/users.html", {"active_nav": "users"})


@login_required
def apikeys(request):
    return render(request, "dashboard/apikeys.html", {"active_nav": "apikeys"})


@login_required
def logs(request):
    return render(request, "dashboard/logs.html", {"active_nav": "logs"})


@login_required
def errors(request):
    return render(request, "dashboard/errors.html", {"active_nav": "errors"})


@login_required
def activity(request):
    return render(request, "dashboard/activity.html", {"active_nav": "activity"})


@login_required
def docs(request):
    return render(request, "dashboard/docs.html", {"active_nav": "docs"})


@login_required
def settings_page(request):
    return render(request, "dashboard/settings.html", {"active_nav": "settings"})


@login_required
def profile(request):
    return render(request, "dashboard/profile.html", {"active_nav": "profile"})
