"""Barcode API: generate (GET/POST), types, download, history."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils import get_client_ip

from .models import BarcodeHistory
from .provider import BarcodeOptions
from .serializers import BarcodeHistorySerializer, GenerateSerializer
from .services import BarcodeService
from .types import SUPPORTED_TYPES


def _options_from(data: dict) -> BarcodeOptions:
    return BarcodeOptions(
        width=data["width"], height=data["height"], scale=data["scale"],
        rotation=data["rotation"], margin=data["margin"],
        fg_color=data["fg_color"], bg_color=data["bg_color"],
        font_size=data["font_size"], show_text=data["show_text"],
        image_type=data["image_type"],
    )


def _tag_request(request, value, type_name):
    """Expose barcode metadata to RequestLogMiddleware for analytics."""
    request._barcode_type = type_name
    request._barcode_value = value


class BarcodeGenerateView(APIView):
    """Generate a barcode. Rendered natively in-process; the response `image`
    points to our own /api/barcode/image endpoint (no external provider)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Barcode"],
        summary="Generate barcode (query params)",
        parameters=[
            OpenApiParameter("code", str, required=True, description="Barcode data"),
            OpenApiParameter("type", str, description="Symbology, default Code128"),
            OpenApiParameter("scale", int), OpenApiParameter("rotation", int),
            OpenApiParameter("fg_color", str), OpenApiParameter("bg_color", str),
            OpenApiParameter("show_text", bool), OpenApiParameter("image_type", str),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        ser = GenerateSerializer(data=request.query_params)
        ser.is_valid(raise_exception=True)
        return self._generate(request, ser.validated_data)

    @extend_schema(tags=["Barcode"], summary="Generate barcode (JSON body)",
                   request=GenerateSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        ser = GenerateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return self._generate(request, ser.validated_data)

    def _generate(self, request, data):
        _tag_request(request, data["code"], data["type"])
        result = BarcodeService().generate(
            value=data["code"],
            type_name=data["type"],
            options=_options_from(data),
            user=request.user,
            api_key=getattr(request, "auth", None),
            client_ip=get_client_ip(request),
            base_url=request.build_absolute_uri("/")[:-1],
        )
        return Response(result)


class BarcodeTypesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(tags=["Barcode"], summary="List supported barcode types",
                   responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response({
            "success": True,
            "count": len(SUPPORTED_TYPES),
            "types": [t.to_dict() for t in SUPPORTED_TYPES],
        })


@extend_schema(
    tags=["Barcode"], summary="Rendered barcode image (public, streamable)",
    description="Returns the barcode image bytes directly — usable in an <img> tag "
                "or shareable URL. Rendered natively by Barcode Cloud.",
    parameters=[
        OpenApiParameter("code", str, required=True), OpenApiParameter("type", str),
        OpenApiParameter("scale", int), OpenApiParameter("rotation", int),
        OpenApiParameter("fg_color", str), OpenApiParameter("bg_color", str),
        OpenApiParameter("show_text", bool), OpenApiParameter("image_type", str),
    ],
    responses={200: OpenApiTypes.BINARY},
)
@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def barcode_image(request):
    """Public image endpoint — the URL returned in the generate response."""
    from django.http import HttpResponse

    _tag_request(request, request.query_params.get("code", ""), request.query_params.get("type", ""))
    ser = GenerateSerializer(data=request.query_params)
    ser.is_valid(raise_exception=True)
    data = ser.validated_data
    content, content_type, _ = BarcodeService().render_bytes(
        value=data["code"], type_name=data["type"], options=_options_from(data),
    )
    resp = HttpResponse(content, content_type=content_type)
    resp["Cache-Control"] = "public, max-age=86400"
    return resp


@extend_schema(tags=["Barcode"], summary="Download rendered barcode (PNG/SVG)",
               responses={200: OpenApiTypes.BINARY})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def barcode_download(request):
    from django.http import HttpResponse

    ser = GenerateSerializer(data=request.query_params)
    ser.is_valid(raise_exception=True)
    data = ser.validated_data
    content, content_type, filename = BarcodeService().render_bytes(
        value=data["code"], type_name=data["type"], options=_options_from(data),
    )
    resp = HttpResponse(content, content_type=content_type)
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


@extend_schema(tags=["Barcode"])
class BarcodeHistoryViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                            mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Barcode generation history. Admins see all; others see their own."""

    serializer_class = BarcodeHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = BarcodeHistory.objects.select_related("user", "api_key").all()
        user = self.request.user
        if not user.is_admin:
            qs = qs.filter(user=user)
        btype = self.request.query_params.get("type")
        if btype:
            qs = qs.filter(barcode_type=btype)
        return qs.order_by("-created_at")
