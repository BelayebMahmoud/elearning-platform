from django.contrib.auth import password_validation
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "role", "bio", "date_joined", "is_active")
        read_only_fields = ("id", "role", "date_joined", "is_active")


class AdminUserSerializer(UserSerializer):
    """Administrators may change role and activation status."""

    class Meta(UserSerializer.Meta):
        read_only_fields = ("id", "date_joined")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    # Self-registration is limited to students and tutors; administrators are
    # created by other administrators (or `createsuperuser`).
    role = serializers.ChoiceField(choices=[Role.STUDENT, Role.TUTOR], default=Role.STUDENT)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "first_name", "last_name", "role")

    def validate(self, attrs):
        password_validation.validate_password(
            attrs["password"], User(**{k: v for k, v in attrs.items() if k != "password"})
        )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AdminCreateUserSerializer(RegisterSerializer):
    role = serializers.ChoiceField(choices=Role.choices, default=Role.STUDENT)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField()
    new_password = serializers.CharField()

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        password_validation.validate_password(value, self.context["request"].user)
        return value


class RoleTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds role and username claims so clients can route without an extra call."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["username"] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data
