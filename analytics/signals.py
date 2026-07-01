"""Incremental aggregate maintenance.

Every persisted :class:`apilogs.models.ApiLog` bumps the counters for its
calendar day so the dashboard reads pre-aggregated rows instead of scanning
the full log table. Uses ``F()`` expressions for atomic, race-safe updates.
Failures never propagate — analytics must not break request logging.
"""
import logging

from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

logger = logging.getLogger("barcode_cloud")


@receiver(post_save, sender="apilogs.ApiLog", dispatch_uid="analytics_bump_daily_usage")
def bump_daily_usage(sender, instance, created, **kwargs):
    if not created:
        return
    from .models import DailyTypeUsage, DailyUsage

    try:
        day = timezone.localtime(instance.created_at).date() if instance.created_at \
            else timezone.localdate()
        ok = 1 if instance.success else 0

        DailyUsage.objects.get_or_create(date=day)
        DailyUsage.objects.filter(date=day).update(
            total_calls=F("total_calls") + 1,
            success_calls=F("success_calls") + ok,
            failure_calls=F("failure_calls") + (1 - ok),
            sum_response_ms=F("sum_response_ms") + (instance.response_time_ms or 0),
        )

        if instance.barcode_type:
            DailyTypeUsage.objects.get_or_create(date=day, barcode_type=instance.barcode_type)
            DailyTypeUsage.objects.filter(date=day, barcode_type=instance.barcode_type).update(
                count=F("count") + 1,
            )
    except Exception:  # pragma: no cover - analytics must never crash logging
        logger.exception("Failed to bump daily usage aggregate")
