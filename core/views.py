"""Health & monitoring endpoints (public — no auth)."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


class HealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    @extend_schema(tags=["Health"], summary="Overall API health",
                   responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(services.full_health())


class SqlHealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    @extend_schema(tags=["Health"], summary="SQL Server health",
                   responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = services.check_sql()
        return Response({"success": data["status"] != "unhealthy", **data})


class TecitHealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    @extend_schema(tags=["Health"], summary="Barcode render engine status",
                   responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = services.check_engine()
        return Response({"success": data["status"] != "unhealthy", **data})
