from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import Role, User


class UserSerializer(serializers.ModelSerializer):
    """Public profile serializer for authenticated users and administration."""

    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "role_display",
            "is_active",
            "is_verified",
            "is_staff",
            "date_joined",
            "last_login",
            "version",
        )
        read_only_fields = (
            "id",
            "role_display",
            "is_staff",
            "date_joined",
            "last_login",
            "version",
        )


class LoginSerializer(serializers.Serializer):
    """Serializer for authenticating existing internal users."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password")

        user = authenticate(username=email, password=password)
        if not user:
            raise serializers.ValidationError("Invalid email or password.")

        if not user.is_active:
            raise serializers.ValidationError(
                "This account has been deactivated. Please contact an administrator."
            )

        if not user.is_verified:
            raise serializers.ValidationError(
                "Account verification required. Please contact an administrator."
            )

        attrs["user"] = user
        return attrs


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for Platform Administrators to provision new users per D-12."""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )
    role = serializers.ChoiceField(
        choices=Role.choices, default=Role.COMMERCIAL_ANALYST
    )

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "password",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "is_verified",
        )
        read_only_fields = ("id",)

    def validate_email(self, value):
        # The model's unique check is case-sensitive, but create_user() lowercases the
        # address; check case-insensitively so a duplicate returns 400, not an IntegrityError.
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email address already exists."
            )
        return email

    def create(self, validated_data):
        password = validated_data.pop("password")
        validated_data.setdefault("is_verified", True)
        validated_data.setdefault("is_active", True)
        user = User.objects.create_user(
            password=password,
            **validated_data,
        )
        return user


class UserAdminUpdateSerializer(serializers.ModelSerializer):
    """Serializer for Platform Administrators to update user role or status."""

    class Meta:
        model = User
        fields = (
            "role",
            "is_active",
            "is_verified",
            "first_name",
            "last_name",
            "version",
        )

    def validate_version(self, value):
        if self.instance and value != self.instance.version:
            raise serializers.ValidationError(
                "This user record has been modified by another process. Please refresh and try again."
            )
        return value

    def validate(self, attrs):
        # Same self-protection as the Django admin and the /deactivate/ action:
        # an administrator cannot change their own role or deactivate themselves.
        request = self.context.get("request")
        if (
            self.instance is not None
            and request is not None
            and self.instance.pk == request.user.pk
        ):
            if "role" in attrs and attrs["role"] != self.instance.role:
                raise PermissionDenied("You cannot change your own role.")
            if attrs.get("is_active") is False:
                raise PermissionDenied("You cannot deactivate your own account.")
        return attrs

    def update(self, instance, validated_data):
        # Increment version for optimistic concurrency
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)
