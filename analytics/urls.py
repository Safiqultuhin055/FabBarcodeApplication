from django.urls import path

from .views import BreakdownView, SummaryView, TimeseriesView

urlpatterns = [
    path("summary", SummaryView.as_view(), name="analytics-summary"),
    path("breakdown", BreakdownView.as_view(), name="analytics-breakdown"),
    path("timeseries", TimeseriesView.as_view(), name="analytics-timeseries"),
]
