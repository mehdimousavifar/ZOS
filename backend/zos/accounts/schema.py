from rest_framework import serializers

from .serializers import UserSerializer

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class LoginResponseSerializer(serializers.Serializer):
    user = UserSerializer()
    csrfToken = serializers.CharField()


class CsrfResponseSerializer(serializers.Serializer):
    csrfToken = serializers.CharField()


class MessageResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class CookieJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.CookieJWTAuthentication"

    name = "CookieJWT"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": "access_token",
        }