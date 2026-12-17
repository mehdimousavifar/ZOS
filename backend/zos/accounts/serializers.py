from rest_framework import serializers

from .models import User
from django.contrib.auth import authenticate

from django.contrib.auth.hashers import check_password
from django.contrib.auth.password_validation import validate_password
class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    class Meta:
        model = User

        fields = (
            "id",
            "username",
            "display_name",
            "role",
            "role_display",
            "must_change_password",
        )

        read_only_fields = fields

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        username = attrs["username"]
        password = attrs["password"]

        user = authenticate(
            request=self.context.get("request"),
            username=username,
            password=password,
        )

        if user is None:
            raise serializers.ValidationError(
                "نام کاربری یا رمز عبور اشتباه است."
            )

        return {"user": user}


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_current_password(self, value):
        user = self.context["request"].user

        if not check_password(value, user.password):
            raise serializers.ValidationError(
                "رمز عبور فعلی صحیح نیست."
            )

        return value

    def validate_new_password(self, value):
        user = self.context["request"].user

        validate_password(value, user)

        return value

    def validate(self, attrs):
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError({
                "new_password": "رمز عبور جدید باید با رمز فعلی متفاوت باشد."
            })

        return attrs