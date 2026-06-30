"""Analytics endpoints."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import AnalyticsService


@extend_schema(tags=["Analytics"], summary="Dashboard widget summary",
               responses={200: OpenApiTypes.OBJECT})
class SummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"success": True, **AnalyticsService().dashboard_summary()})


@extend_schema(tags=["Analytics"], summary="Top barcode types & top consumers",
               responses={200: OpenApiTypes.OBJECT})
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
    tags=["Analytics"], summary="Usage time series",
    parameters=[OpenApiParameter("period", str,
                description="daily | weekly | monthly | yearly")],
    responses={200: OpenApiTypes.OBJECT},
)
class TimeseriesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get("period", "daily")
        return Response({"success": True, **AnalyticsService().timeseries(period)})
