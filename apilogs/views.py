"""Log & audit endpoints (admin/developer)."""
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from core.permissions import IsDeveloperOrAdmin

from .models import ActivityLog, ApiLog
from .serializers import ActivityLogSerializer, ApiLogSerializer


@extend_schema(tags=["Logs"])
class ApiLogViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                    viewsets.GenericViewSet):
    """All API request logs (filter: ?error=true, ?status=, ?type=)."""

    serializer_class = ApiLogSerializer
    permission_classes = [IsAuthenticated, IsDeveloperOrAdmin]

    def get_queryset(self):
        qs = ApiLog.objects.select_related("user").all()
        params = self.request.query_params
        if params.get("error") in ("1", "true", "True"):
            qs = qs.filter(status_code__gte=400)
        if params.get("status"):
            qs = qs.filter(status_code=params["status"])
        if params.get("type"):
            qs = qs.filter(barcode_type=params["type"])
        return qs.order_by("-created_at")


@extend_schema(tags=["Logs"])
class ErrorLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Failed requests only (status >= 400)."""

    serializer_class = ApiLogSerializer
    permission_classes = [IsAuthenticated, IsDeveloperOrAdmin]

    def get_queryset(self):
        return ApiLog.objects.filter(status_code__gte=400).select_related("user") \
            .order_by("-created_at")


@extend_schema(tags=["Logs"])
class ActivityLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Activity timeline / audit trail."""

    serializer_class = ActivityLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = ActivityLog.objects.select_related("actor").all()
        if not self.request.user.is_admin:
            qs = qs.filter(actor=self.request.user)
        return qs.order_by("-created_at")
