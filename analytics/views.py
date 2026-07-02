"""Analytics endpoints."""
import csv

from django.http import StreamingHttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    BreakdownSerializer,
    HourlySerializer,
    SummarySerializer,
    TimeseriesSerializer,
)
from .services import AnalyticsService


@extend_schema(tags=["Analytics"], summary="Dashboard widget summary",
               responses={200: SummarySerializer})
class SummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"success": True, **AnalyticsService().dashboard_summary()})


@extend_schema(tags=["Analytics"], summary="Top barcode types & top consumers",
               responses={200: BreakdownSerializer})
class BreakdownView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        svc = AnalyticsService()
        return Response({
            "success": True,
            "top_types": svc.top_barcode_types(),
            "top_consumers": svc.top_consumers(),
            "status": svc.status_breakdown(),
        })


@extend_schema(
    tags=["Analytics"], summary="Usage time series (from persisted aggregates)",
    parameters=[OpenApiParameter("period", str,
                description="daily | weekly | monthly | yearly")],
    responses={200: TimeseriesSerializer},
)
class TimeseriesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get("period", "daily")
        return Response({"success": True, **AnalyticsService().timeseries(period)})


@extend_schema(
    tags=["Analytics"], summary="Calls by hour-of-day",
    parameters=[OpenApiParameter("days", int, description="look-back window (default 7)")],
    responses={200: HourlySerializer},
)
class HourlyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            days = max(1, min(365, int(request.query_params.get("days", 7))))
        except (TypeError, ValueError):
            days = 7
        return Response({"success": True, **AnalyticsService().hourly_distribution(days)})


@extend_schema(tags=["Analytics"], summary="QR analytics summary + breakdowns",
               responses={200: OpenApiTypes.OBJECT})
class QRSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"success": True, **AnalyticsService().qr_summary()})


@extend_schema(
    tags=["Analytics"], summary="QR generation time series",
    parameters=[OpenApiParameter("period", str,
                description="daily | weekly | monthly | yearly")],
    responses={200: OpenApiTypes.OBJECT},
)
class QRTimeseriesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get("period", "daily")
        return Response({"success": True, **AnalyticsService().qr_timeseries(period)})


class _Echo:
    """csv.writer target that returns rows instead of writing to a buffer."""

    def write(self, value):
        return value


@extend_schema(
    tags=["Analytics"], summary="Export daily usage as CSV",
    responses={(200, "text/csv"): OpenApiTypes.BINARY},
)
class ExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        writer = csv.writer(_Echo())
        rows = AnalyticsService().daily_export_rows()
        response = StreamingHttpResponse(
            (writer.writerow(row) for row in rows), content_type="text/csv",
        )
        response["Content-Disposition"] = 'attachment; filename="daily_usage.csv"'
        return response
