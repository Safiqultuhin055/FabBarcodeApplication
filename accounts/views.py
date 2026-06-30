"""Auth + user management API views."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from core.permissions import IsAdmin

from .models import User
from .serializers import (
    BrandedTokenObtainPairSerializer,
    ChangePasswordSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)
from .services import UserService


@extend_schema(tags=["Auth"], summary="Obtain JWT access & refresh tokens")
class LoginView(TokenObtainPairView):
    serializer_class = BrandedTokenObtainPairSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


@extend_schema(tags=["Auth"], summary="Refresh a JWT access token")
class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []


class MeView(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Current authenticated user profile",
                   responses={200: UserSerializer})
    def list(self, request):
        return Response({"success": True, "user": UserSerializer(request.user).data})

    @extend_schema(tags=["Auth"], summary="Update own profile",
                   request=OpenApiTypes.OBJECT, responses={200: UserSerializer})
    def partial_update_me(self, request):
        allowed = {"full_name", "company", "phone", "avatar_color", "email"}
        fields = {k: v for k, v in request.data.items() if k in allowed}
        user = UserService().update_user(request.user.pk, **fields)
        return Response({"success": True, "user": UserSerializer(user).data})

    @extend_schema(tags=["Auth"], summary="Change own password",
                   request=ChangePasswordSerializer, responses={200: OpenApiTypes.OBJECT})
    def change_password(self, request):
        ser = ChangePasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        UserService().change_password(
            request.user,
            ser.validated_data["current_password"],
            ser.validated_data["new_password"],
        )
        return Response({"success": True, "detail": "Password updated."})


@extend_schema(tags=["Users"])
class UserViewSet(viewsets.ModelViewSet):
    """Admin-only user management."""

    queryset = User.objects.all().order_by("-date_joined")
    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        if self.action in ("update", "partial_update"):
            return UserUpdateSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        ser = UserCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        user = UserService().create_user(
            username=data["username"],
            password=data["password"],
            email=data.get("email", ""),
            role=data.get("role"),
            full_name=data.get("full_name", ""),
            company=data.get("company", ""),
            phone=data.get("phone", ""),
            avatar_color=data.get("avatar_color", "#2563eb"),
            is_active=data.get("is_active", True),
        )
        return Response(
            {"success": True, "user": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        ser = UserUpdateSerializer(data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        user = UserService().update_user(kwargs["pk"], **ser.validated_data)
        return Response({"success": True, "user": UserSerializer(user).data})

    def destroy(self, request, *args, **kwargs):
        UserService().delete_user(kwargs["pk"])
        return Response({"success": True, "detail": "User deleted."},
                        status=status.HTTP_200_OK)
