"""Analytics service.

Reads pre-aggregated rows from :mod:`analytics.models` (kept fresh by the
``post_save`` signal / ``rollup_analytics`` command) and falls back to a live
scan of ``api_log`` when no aggregate rows exist yet (e.g. a fresh install).
"""
from datetime import timedelta

from django.db import DatabaseError
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import (
    ExtractHour,
    TruncDay,
    TruncMonth,
    TruncWeek,
    TruncYear,
)
from django.utils import timezone

from apilogs.models import ApiLog
from barcodes.models import BarcodeHistory

from .models import DailyTypeUsage, DailyUsage

User = None  # resolved lazily to avoid import-time app-loading issues


def _user_model():
    global User
    if User is None:
        from django.contrib.auth import get_user_model

        User = get_user_model()
    return User


# Trunc fn + how many buckets to keep, per period.
PERIODS = {
    "daily": (TruncDay, 30),
    "weekly": (TruncWeek, 26),
    "monthly": (TruncMonth, 12),
    "yearly": (TruncYear, 5),
}


def _pct_change(current: float, previous: float) -> float:
    """Percentage change current-vs-previous. 0->positive reads as 100%."""
    if previous:
        return round(((current - previous) / previous) * 100, 1)
    return 100.0 if current else 0.0


class AnalyticsService:
    # ---- dashboard widgets -------------------------------------------------
    def dashboard_summary(self) -> dict:
        now = timezone.now()
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        # First day of previous month.
        last_month_end = start_month - timedelta(days=1)
        start_last_month = last_month_end.replace(day=1)

        logs = ApiLog.objects.all()
        total_calls = logs.count()
        today_calls = logs.filter(created_at__gte=start_today).count()
        yest_calls = logs.filter(created_at__gte=yesterday, created_at__lt=start_today).count()
        month_calls = logs.filter(created_at__gte=start_month).count()
        last_month_calls = logs.filter(
            created_at__gte=start_last_month, created_at__lt=start_month
        ).count()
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
            # Growth deltas (percentage change vs the prior period).
            "today_growth": _pct_change(today_calls, yest_calls),
            "monthly_growth": _pct_change(month_calls, last_month_calls),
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
    def _aggregate_rows(self, period: str):
        """Time-bucketed rows from the aggregate table for the given period."""
        trunc, limit = PERIODS.get(period, PERIODS["daily"])
        since_map = {"daily": 30, "weekly": 182, "monthly": 365, "yearly": 365 * 5}
        since = timezone.localdate() - timedelta(days=since_map.get(period, 30))
        return (
            DailyUsage.objects.filter(date__gte=since)
            .annotate(bucket=trunc("date"))
            .values("bucket")
            .annotate(
                total_count=Sum("total_calls"),
                success_count=Sum("success_calls"),
                failure_count=Sum("failure_calls"),
            )
            .order_by("bucket")
        )

    def _live_rows(self, period: str):
        """Fallback: bucket straight from api_log when no aggregates exist."""
        trunc, _ = PERIODS.get(period, PERIODS["daily"])
        since_map = {"daily": 30, "weekly": 182, "monthly": 365, "yearly": 365 * 5}
        since = timezone.now() - timedelta(days=since_map.get(period, 30))
        return (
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

    def timeseries(self, period: str = "daily") -> dict:
        if period not in PERIODS:
            period = "daily"
        # Prefer persisted aggregates; degrade to a live scan if the rollup
        # table is empty/absent (e.g. migrations not yet applied) so the
        # dashboard never hard-fails.
        source = "aggregate"
        try:
            if DailyUsage.objects.exists():
                rows = list(self._aggregate_rows(period))
            else:
                rows, source = self._live_rows(period), "live"
        except DatabaseError:
            rows, source = self._live_rows(period), "live"

        labels, totals, successes, failures = [], [], [], []
        for r in rows:
            b = r["bucket"]
            labels.append(b.strftime("%Y-%m-%d") if b else "")
            totals.append(r["total_count"] or 0)
            successes.append(r["success_count"] or 0)
            failures.append(r["failure_count"] or 0)
        return {
            "period": period,
            "source": source,
            "labels": labels,
            "total": totals,
            "success": successes,
            "failure": failures,
        }

    # ---- hourly distribution ----------------------------------------------
    def hourly_distribution(self, days: int = 7) -> dict:
        """Calls bucketed by hour-of-day over the last ``days`` days."""
        since = timezone.now() - timedelta(days=days)
        rows = (
            ApiLog.objects.filter(created_at__gte=since)
            .annotate(hour=ExtractHour("created_at"))
            .values("hour")
            .annotate(count=Count("id"))
        )
        buckets = {int(r["hour"]): r["count"] for r in rows if r["hour"] is not None}
        return {
            "days": days,
            "labels": [f"{h:02d}:00" for h in range(24)],
            "counts": [buckets.get(h, 0) for h in range(24)],
        }

    # ---- QR analytics (over QRCodeHistory) ---------------------------------
    def qr_summary(self) -> dict:
        from qrcodes.models import QRCodeHistory
        from qrcodes.payloads import resolve_qr_type

        now = timezone.now()
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        qs = QRCodeHistory.objects.all()
        total = qs.count()
        today = qs.filter(created_at__gte=start_today).count()
        month = qs.filter(created_at__gte=start_month).count()
        avg_ms = qs.aggregate(v=Avg("response_time_ms"))["v"] or 0

        by_type = list(
            qs.values("payload_type").annotate(count=Count("id")).order_by("-count")
        )
        top_type = by_type[0]["payload_type"] if by_type else None

        # Roll type counts up to categories via the payload registry.
        cats: dict[str, int] = {}
        for row in by_type:
            t = resolve_qr_type(row["payload_type"])
            cat = t.category if t else "Other"
            cats[cat] = cats.get(cat, 0) + row["count"]

        return {
            "total_qr": total,
            "today_qr": today,
            "monthly_qr": month,
            "types_used": len(by_type),
            "most_used_type": top_type,
            "avg_response_time_ms": round(avg_ms, 1),
            "top_types": by_type[:10],
            "by_category": [{"category": k, "count": v} for k, v in
                            sorted(cats.items(), key=lambda x: -x[1])],
        }

    def qr_timeseries(self, period: str = "daily") -> dict:
        from qrcodes.models import QRCodeHistory

        trunc, _ = PERIODS.get(period, PERIODS["daily"])
        since_map = {"daily": 30, "weekly": 182, "monthly": 365, "yearly": 365 * 5}
        since = timezone.now() - timedelta(days=since_map.get(period, 30))
        rows = (
            QRCodeHistory.objects.filter(created_at__gte=since)
            .annotate(bucket=trunc("created_at"))
            .values("bucket")
            .annotate(total_count=Count("id"))
            .order_by("bucket")
        )
        labels, totals = [], []
        for r in rows:
            labels.append(r["bucket"].strftime("%Y-%m-%d") if r["bucket"] else "")
            totals.append(r["total_count"])
        return {"period": period, "labels": labels, "total": totals}

    # ---- CSV export --------------------------------------------------------
    def daily_export_rows(self):
        """Yield header + one row per stored day, newest first."""
        yield ["date", "total_calls", "success_calls", "failure_calls",
               "avg_response_ms", "success_rate"]
        for d in DailyUsage.objects.all():
            yield [d.date.isoformat(), d.total_calls, d.success_calls,
                   d.failure_calls, d.avg_response_ms, d.success_rate]
