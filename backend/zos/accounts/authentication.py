from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import AuthSession



class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = request.COOKIES.get("access_token")

        if not raw_token:
            return None

        validated_token = self.get_validated_token(raw_token)

        user = self.get_user(validated_token)

        session_id = validated_token.get("session_id")
        auth_version = validated_token.get("auth_version")

        if not session_id or auth_version != user.auth_version:
            raise AuthenticationFailed("اعتبار ورود شما پایان یافته است.")

        session_exists = AuthSession.objects.filter(
            id=session_id,
            user=user,
            auth_version=user.auth_version,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).exists()

        if not session_exists:
            raise AuthenticationFailed("نشست شما معتبر نیست.")

        SessionAuthentication().enforce_csrf(request)

        return user, validated_token