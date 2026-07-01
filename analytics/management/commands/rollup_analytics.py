"""Rebuild persisted analytics aggregates from the raw ``api_log`` table.

    manage.py rollup_analytics             # rebuild all days present in logs
    manage.py rollup_analytics --days 30   # only the last 30 days
    manage.py rollup_analytics --truncate  # wipe aggregates first (full repair)

Idempotent: safe to run repeatedly (e.g. from a nightly cron / scheduled task).
Recomputes ``distinct_users`` accurately, which the incremental signal cannot.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from analytics.models import DailyTypeUsage, DailyUsage
from apilogs.models import ApiLog


class Command(BaseCommand):
    help = "Rebuild DailyUsage / DailyTypeUsage aggregates from api_log."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=None,
                            help="Only rebuild the last N days.")
        parser.add_argument("--truncate", action="store_true",
                            help="Delete existing aggregate rows first.")

    def handle(self, *args, **opts):
        logs = ApiLog.objects.all()
        if opts["days"]:
            since = timezone.now() - timedelta(days=opts["days"])
            logs = logs.filter(created_at__gte=since)

        if opts["truncate"]:
            DailyUsage.objects.all().delete()
            DailyTypeUsage.objects.all().delete()
            self.stdout.write("Truncated existing aggregates.")

        daily = (
            logs.annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(
                total=Count("id"),
                ok=Count("id", filter=Q(success=True)),
                bad=Count("id", filter=Q(success=False)),
                rt=Sum("response_time_ms"),
                users=Count("user", distinct=True),
            )
            .order_by("day")
        )
        n_days = 0
        for row in daily:
            if not row["day"]:
                continue
            DailyUsage.objects.update_or_create(
                date=row["day"],
                defaults={
                    "total_calls": row["total"],
                    "success_calls": row["ok"],
                    "failure_calls": row["bad"],
                    "sum_response_ms": row["rt"] or 0,
                    "distinct_users": row["users"] or 0,
                },
            )
            n_days += 1

        types = (
            logs.filter(barcode_type__isnull=False)
            .annotate(day=TruncDate("created_at"))
            .values("day", "barcode_type")
            .annotate(count=Count("id"))
        )
        n_types = 0
        for row in types:
            if not row["day"]:
                continue
            DailyTypeUsage.objects.update_or_create(
                date=row["day"], barcode_type=row["barcode_type"],
                defaults={"count": row["count"]},
            )
            n_types += 1

        self.stdout.write(self.style.SUCCESS(
            f"Rolled up {n_days} day(s), {n_types} type-day row(s)."
        ))
