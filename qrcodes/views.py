"""QR API: generate (JSON), public image, render-with-logo, types, download, history."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    parser_classes,
    permission_classes,
)
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils import get_client_ip

from .models import QRCodeHistory
from .payloads import QR_TYPES
from .serializers import QRGenerateSerializer, QRHistorySerializer
from .services import QRService

MAX_LOGO_BYTES = 2 * 1024 * 1024  # 2 MB


def _tag(request, qtype):
    request._barcode_type = f"QR:{qtype}"
    request._barcode_value = qtype


def _load_logo(uploaded):
    """Validate + re-encode an uploaded logo (never trust raw bytes)."""
    from rest_framework.exceptions import ValidationError as DRFValidationError

    if uploaded is None:
        return None
    if uploaded.size > MAX_LOGO_BYTES:
        raise DRFValidationError({"logo": "Logo must be ≤ 2 MB."})
    try:
        from PIL import Image

        img = Image.open(uploaded)
        img.load()
        img = img.convert("RGB")
        img.thumbnail((512, 512))
        return img
    except Exception as exc:  # noqa: BLE001
        raise DRFValidationError({"logo": f"Invalid image: {exc}"}) from exc


class QRGenerateView(APIView):
    """Generate a QR (native engine). Response `image` points to /api/qr/image."""

    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["QR"], summary="Generate QR code (JSON)",
                   request=QRGenerateSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        ser = QRGenerateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        _tag(request, ser.validated_data["type"])
        result = QRService().generate(
            data=ser.validated_data,
            user=request.user,
            api_key=getattr(request, "auth", None),
            client_ip=get_client_ip(request),
            base_url=request.build_absolute_uri("/")[:-1],
        )
        return Response(result)


@extend_schema(
    tags=["QR"], summary="Rendered QR image (public, streamable)",
    parameters=[
        OpenApiParameter("type", str, required=True, description="Content type key"),
        OpenApiParameter("scale", int), OpenApiParameter("ecc", str),
        OpenApiParameter("fg_color", str), OpenApiParameter("bg_color", str),
        OpenApiParameter("module_style", str), OpenApiParameter("gradient", str),
        OpenApiParameter("image_type", str),
    ],
    responses={200: OpenApiTypes.BINARY},
)
@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def qr_image(request):
    from django.http import HttpResponse

    ser = QRGenerateSerializer(data=request.query_params)
    ser.is_valid(raise_exception=True)
    _tag(request, ser.validated_data["type"])
    content, content_type, _ = QRService().render_bytes(data=ser.validated_data)
    resp = HttpResponse(content, content_type=content_type)
    resp["Cache-Control"] = "public, max-age=86400"
    return resp


@extend_schema(tags=["QR"], summary="Render QR with optional centre logo (multipart)",
               responses={200: OpenApiTypes.BINARY})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def qr_render(request):
    from django.http import HttpResponse

    ser = QRGenerateSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    logo = _load_logo(request.FILES.get("logo"))
    content, content_type, filename = QRService().render_bytes(
        data=ser.validated_data, logo=logo,
    )
    resp = HttpResponse(content, content_type=content_type)
    resp["Content-Disposition"] = f'inline; filename="{filename}"'
    return resp


@extend_schema(tags=["QR"], summary="Download QR image (PNG/SVG)",
               responses={200: OpenApiTypes.BINARY})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def qr_download(request):
    from django.http import HttpResponse

    ser = QRGenerateSerializer(data=request.query_params)
    ser.is_valid(raise_exception=True)
    content, content_type, filename = QRService().render_bytes(data=ser.validated_data)
    resp = HttpResponse(content, content_type=content_type)
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


class QRTypesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(tags=["QR"], summary="List QR content types + field specs",
                   responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response({
            "success": True,
            "count": len(QR_TYPES),
            "types": [t.to_dict() for t in QR_TYPES],
        })


@extend_schema(tags=["QR"])
class QRHistoryViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                       mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """QR generation history. Admins see all; others see their own."""

    serializer_class = QRHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = QRCodeHistory.objects.select_related("user", "api_key").all()
        user = self.request.user
        if not user.is_admin:
            qs = qs.filter(user=user)
        ptype = self.request.query_params.get("type")
        if ptype:
            qs = qs.filter(payload_type=ptype)
        return qs.order_by("-created_at")
