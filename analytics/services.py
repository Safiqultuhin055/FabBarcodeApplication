"""Analytics service — aggregates over ApiLog and BarcodeHistory."""
from datetime import timedelta

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.utils import timezone

from apilogs.models import ApiLog
from barcodes.models import BarcodeHistory

User = None  # resolved lazily to avoid import-time app-loading issues


def _user_model():
    global User
    if User is None:
        from django.contrib.auth import get_user_model

        User = get_user_model()
    return User


PERIODS = {
    "daily": (TruncDay, 30),
    "weekly": (TruncWeek, 26),
    "monthly": (TruncMonth, 12),
    "yearly": (TruncYear, 5),
}


class AnalyticsService:
    # ---- dashboard widgets -------------------------------------------------
    def dashboard_summary(self) -> dict:
        now = timezone.now()
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        logs = ApiLog.objects.all()
        total_calls = logs.count()
        today_calls = logs.filter(created_at__gte=start_today).count()
        month_calls = logs.filter(created_at__gte=start_month).count()
        avg_ms = logs.aggregate(v=Avg("response_time_ms"))["v"] or 0
        success = logs.filter(success=True).count()
        success_rate = round((success / total_calls) * 100, 1) if total_calls else 100.0

        top_type = (
            BarcodeHistory.objects.values("barcode_type")
            .annotate(c=Count("id")).order_by("-c").first()
        )

        return {
            "total_api_calls": total_calls,
            "today_calls": today_calls,
            "monthly_calls": month_calls,
            "total_users": _user_model().objects.count(),
            "active_users": _user_model().objects.filter(is_active=True).count(),
            "most_used_type": top_type["barcode_type"] if top_type else None,
            "avg_response_time_ms": round(avg_ms, 1),
            "success_rate": success_rate,
            "failure_rate": round(100 - success_rate, 1),
            "total_barcodes": BarcodeHistory.objects.count(),
        }

    # ---- breakdowns --------------------------------------------------------
    def top_barcode_types(self, limit: int = 8) -> list[dict]:
        return list(
            BarcodeHistory.objects.values("barcode_type")
            .annotate(count=Count("id")).order_by("-count")[:limit]
        )

    def top_consumers(self, limit: int = 8) -> list[dict]:
        return list(
            ApiLog.objects.filter(user__isnull=False)
            .values("user__username")
            .annotate(count=Count("id"))
            .order_by("-count")[:limit]
        )

    def status_breakdown(self) -> dict:
        rows = ApiLog.objects.aggregate(
            ok=Count("id", filter=Q(success=True)),
            failed=Count("id", filter=Q(success=False)),
        )
        return {"success": rows["ok"] or 0, "failure": rows["failed"] or 0}

    # ---- time series -------------------------------------------------------
    def timeseries(self, period: str = "daily") -> dict:
        trunc, limit = PERIODS.get(period, PERIODS["daily"])
        since_map = {"daily": 30, "weekly": 182, "monthly": 365, "yearly": 365 * 5}
        since = timezone.now() - timedelta(days=since_map.get(period, 30))
        rows = (
            ApiLog.objects.filter(created_at__gte=since)
            .annotate(bucket=trunc("created_at"))
            .values("bucket")
            .annotate(
                total_count=Count("id"),
                success_count=Count("id", filter=Q(success=True)),
                failure_count=Count("id", filter=Q(success=False)),
            )
            .order_by("bucket")
        )
        labels, totals, successes, failures = [], [], [], []
        for r in rows:
            labels.append(r["bucket"].strftime("%Y-%m-%d") if r["bucket"] else "")
            totals.append(r["total_count"])
            successes.append(r["success_count"])
            failures.append(r["failure_count"])
        return {
            "period": period,
            "labels": labels,
            "total": totals,
            "success": successes,
            "failure": failures,
        }
