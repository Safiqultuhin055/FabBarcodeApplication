from django.urls import path

from .views import (
    BreakdownView,
    ExportView,
    HourlyView,
    QRSummaryView,
    QRTimeseriesView,
    SummaryView,
    TimeseriesView,
)

urlpatterns = [
    path("summary", SummaryView.as_view(), name="analytics-summary"),
    path("breakdown", BreakdownView.as_view(), name="analytics-breakdown"),
    path("timeseries", TimeseriesView.as_view(), name="analytics-timeseries"),
    path("hourly", HourlyView.as_view(), name="analytics-hourly"),
    path("export", ExportView.as_view(), name="analytics-export"),
    path("qr/summary", QRSummaryView.as_view(), name="analytics-qr-summary"),
    path("qr/timeseries", QRTimeseriesView.as_view(), name="analytics-qr-timeseries"),
]
