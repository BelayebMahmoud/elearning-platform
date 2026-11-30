from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.core.activity import log_activity
from apps.core.exceptions import DomainError
from apps.core.permissions import IsAdmin

from .models import User
from .serializers import (
    AdminCreateUserSerializer,
    AdminUserSerializer,
    ChangePasswordSerializer,
    RegisterSerializer,
    RoleTokenObtainPairSerializer,
    UserSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = RoleTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)

    def perform_create(self, serializer):
        user = serializer.save()
        log_activity(user, "user.registered", f"{user.username} registered as {user.role.lower()}", user)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserAdminViewSet(viewsets.ModelViewSet):
    """Administrators manage user accounts and roles."""

    permission_classes = (IsAdmin,)
    queryset = User.objects.all().order_by("-date_joined")
    filterset_fields = ("role", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering_fields = ("date_joined", "username", "role")

    def get_serializer_class(self):
        return AdminCreateUserSerializer if self.action == "create" else AdminUserSerializer

    def perform_create(self, serializer):
        user = serializer.save()
        log_activity(self.request.user, "user.created", f"Admin created {user.username} ({user.role})", user)

    def perform_update(self, serializer):
        before = serializer.instance.role, serializer.instance.is_active
        user = serializer.save()
        if before != (user.role, user.is_active):
            log_activity(
                self.request.user,
                "user.updated",
                f"{user.username}: role={user.role}, active={user.is_active}",
                user,
            )

    def perform_destroy(self, instance):
        if instance == self.request.user:
            raise DomainError("You cannot delete your own account.")
        log_activity(self.request.user, "user.deleted", f"Deleted user {instance.username}")
        instance.delete()

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user == request.user:
            raise DomainError("You cannot deactivate your own account.")
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        log_activity(request.user, "user.updated", f"{user.username} active={user.is_active}", user)
        return Response(AdminUserSerializer(user).data)
