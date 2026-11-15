from django.contrib.auth import password_validation
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User

MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB


class UserSerializer(serializers.ModelSerializer):
    """Public-safe representation of a user (never includes the password)."""

    class Meta:
        model = User
        fields = ["id", "full_name", "email", "phone_number", "profile_image", "created_at"]
        read_only_fields = ["id", "email", "created_at"]  # email can't be edited

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Full name must be at least 2 characters.")
        return value

    def validate_profile_image(self, image):
        if image and image.size > MAX_IMAGE_SIZE:
            raise serializers.ValidationError("Image must be smaller than 2 MB.")
        return image


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password_confirm = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["id", "full_name", "email", "phone_number", "password", "password_confirm"]
        read_only_fields = ["id"]

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Full name must be at least 2 characters.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        # Runs Django's validators: min length, common passwords, all-numeric, similarity
        candidate = User(email=attrs.get("email"), full_name=attrs.get("full_name"))
        try:
            password_validation.validate_password(attrs["password"], user=candidate)
        except Exception as exc:  # DjangoValidationError
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class LoginSerializer(TokenObtainPairSerializer):
    """Standard JWT login, plus the user's profile in the response."""

    def validate(self, attrs):
        attrs["email"] = attrs["email"].strip().lower()  # emails are stored lowercase
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user, context=self.context).data
        return data


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        try:
            password_validation.validate_password(value, user=self.context["request"].user)
        except Exception as exc:
            raise serializers.ValidationError(list(getattr(exc, "messages", [str(exc)])))
        return value
