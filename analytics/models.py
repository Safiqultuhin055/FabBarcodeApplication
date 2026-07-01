"""Persisted analytics rollup tables.

Instead of scanning the whole ``api_log`` table on every dashboard load,
usage is rolled up into per-day aggregate rows. Two paths keep them fresh:

  * incremental — a ``post_save`` signal on :class:`apilogs.models.ApiLog`
    bumps the current day's counters (see ``analytics.signals``);
  * batch       — ``manage.py rollup_analytics`` rebuilds any date range
    from the raw logs (backfill / repair).

Weekly / monthly / yearly series are derived by grouping the daily rows,
so daily is the single stored granularity.
"""
from django.db import models


class DailyUsage(models.Model):
    """One row per calendar day of API traffic."""

    date = models.DateField(unique=True, db_index=True)
    total_calls = models.PositiveIntegerField(default=0)
    success_calls = models.PositiveIntegerField(default=0)
    failure_calls = models.PositiveIntegerField(default=0)
    # Sum of response times (ms); avg = sum_response_ms / total_calls.
    sum_response_ms = models.BigIntegerField(default=0)
    # Distinct authenticated users seen that day. Only accurate after a
    # rollup pass — the incremental signal leaves it untouched (can drift).
    distinct_users = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analytics_daily_usage"
        ordering = ["-date"]
        verbose_name = "Daily usage"
        verbose_name_plural = "Daily usage"

    def __str__(self) -> str:
        return f"{self.date}: {self.total_calls} calls"

    @property
    def avg_response_ms(self) -> float:
        return round(self.sum_response_ms / self.total_calls, 1) if self.total_calls else 0.0

    @property
    def success_rate(self) -> float:
        return round((self.success_calls / self.total_calls) * 100, 1) if self.total_calls else 100.0


class DailyTypeUsage(models.Model):
    """Per-day, per-barcode-type call counts (drives type trends)."""

    date = models.DateField(db_index=True)
    barcode_type = models.CharField(max_length=40, db_index=True)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "analytics_daily_type_usage"
        ordering = ["-date", "-count"]
        unique_together = ("date", "barcode_type")
        verbose_name = "Daily type usage"
        verbose_name_plural = "Daily type usage"

    def __str__(self) -> str:
        return f"{self.date} {self.barcode_type}: {self.count}"
