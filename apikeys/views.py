"""API key management endpoints."""
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import IsDeveloperOrAdmin

from .models import APIKey
from .serializers import APIKeyCreateSerializer, APIKeySerializer


@extend_schema(tags=["API Keys"])
class APIKeyViewSet(viewsets.ModelViewSet):
    """Create, list, revoke API keys. Admins see all; others see their own."""

    serializer_class = APIKeySerializer
    permission_classes = [IsAuthenticated, IsDeveloperOrAdmin]

    def get_queryset(self):
        qs = APIKey.objects.select_related("owner").all()
        if not self.request.user.is_admin:
            qs = qs.filter(owner=self.request.user)
        return qs.order_by("-created_at")

    @extend_schema(request=APIKeyCreateSerializer, summary="Create API key (raw shown once)")
    def create(self, request, *args, **kwargs):
        ser = APIKeyCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        instance, raw = APIKey.generate(
            name=ser.validated_data["name"],
            owner=request.user,
            rate_limit_per_min=ser.validated_data["rate_limit_per_min"],
        )
        data = APIKeySerializer(instance).data
        data["key"] = raw  # only returned at creation time
        return Response(
            {"success": True, "detail": "Store this key now — it will not be shown again.",
             "apikey": data},
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(summary="Revoke (deactivate) an API key")
    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        key = self.get_object()
        key.is_active = False
        key.revoked_at = timezone.now()
        key.save(update_fields=["is_active", "revoked_at"])
        return Response({"success": True, "detail": "API key revoked."})

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response({"success": True, "detail": "API key deleted."})
