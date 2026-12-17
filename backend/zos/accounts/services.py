import hashlib
from datetime import datetime, timezone

from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AuthSession, User


def hash_jti(jti: str) -> bytes:
    return hashlib.sha256(jti.encode()).digest()


@transaction.atomic
def create_auth_session(user: User):
    current_user = User.objects.select_for_update().get(pk=user.pk)

    if (
        not current_user.is_active
        or current_user.password != user.password
        or current_user.auth_version != user.auth_version
    ):
        raise AuthenticationFailed("اطلاعات ورود معتبر نیست.")

    refresh = RefreshToken.for_user(current_user)

    expires_at = datetime.fromtimestamp(
        int(refresh["exp"]),
        tz=timezone.utc,
    )

    session = AuthSession.objects.create(
        user=current_user,
        auth_version=current_user.auth_version,
        refresh_jti_hash=hash_jti(refresh["jti"]),
        expires_at=expires_at,
    )

    refresh["session_id"] = str(session.id)
    refresh["auth_version"] = current_user.auth_version

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": current_user,
    }