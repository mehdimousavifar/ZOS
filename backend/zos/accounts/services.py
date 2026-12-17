import hashlib
import hmac

from datetime import datetime, timezone

from django.db import transaction
from django.utils import timezone as django_timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .models import AuthSession, User

def hash_jti(jti: str) -> bytes:
    return hashlib.sha256(jti.encode()).digest()


def revoke_all_sessions(user: User):
    user.auth_sessions.filter(
        revoked_at__isnull=True,
    ).update(
        revoked_at=django_timezone.now(),
    )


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


@transaction.atomic
def refresh_auth_session(raw_refresh):
    try:
        old_refresh = RefreshToken(raw_refresh)
    except TokenError:
        raise AuthenticationFailed("توکن تمدید معتبر نیست.")

    user_id = old_refresh.get("user_id")
    session_id = old_refresh.get("session_id")
    auth_version = old_refresh.get("auth_version")

    if not user_id or not session_id:
        raise AuthenticationFailed("اطلاعات نشست معتبر نیست.")

    user = User.objects.select_for_update().filter(
        pk=user_id,
        is_active=True,
        auth_version=auth_version,
    ).first()

    if user is None:
        raise AuthenticationFailed("دسترسی کاربر معتبر نیست.")

    session = AuthSession.objects.select_for_update().filter(
        id=session_id,
        user=user,
        auth_version=user.auth_version,
        revoked_at__isnull=True,
        expires_at__gt=django_timezone.now(),
    ).first()

    if session is None:
        raise AuthenticationFailed("نشست شما معتبر نیست.")

    old_jti_hash = hash_jti(old_refresh["jti"])

    if not hmac.compare_digest(
        bytes(session.refresh_jti_hash),
        old_jti_hash,
    ):
        raise AuthenticationFailed("توکن تمدید معتبر نیست.")

    new_refresh = RefreshToken.for_user(user)

    new_refresh["session_id"] = str(session.id)
    new_refresh["auth_version"] = user.auth_version
    new_refresh["exp"] = int(session.expires_at.timestamp())

    new_access = new_refresh.access_token

    new_access["exp"] = min(
        new_access["exp"],
        new_refresh["exp"],
    )

    session.refresh_jti_hash = hash_jti(new_refresh["jti"])

    session.save(update_fields=["refresh_jti_hash"])

    return {
        "access": str(new_access),
        "refresh": str(new_refresh),
        "expires_at": session.expires_at,
    }



def revoke_auth_session(raw_refresh, raw_access):
    tokens = (
        (RefreshToken, raw_refresh),
        (AccessToken, raw_access),
    )

    for token_class, raw_token in tokens:
        if not raw_token:
            continue

        try:
            token = token_class(raw_token)
        except TokenError:
            continue

        session_id = token.get("session_id")
        user_id = token.get("user_id")

        if not session_id or not user_id:
            continue

        AuthSession.objects.filter(
            id=session_id,
            user_id=user_id,
            revoked_at__isnull=True,
        ).update(
            revoked_at=django_timezone.now(),
        )

        return


@transaction.atomic
def change_password(user, new_password, session_id):
    current_user = User.objects.select_for_update().get(
        pk=user.pk,
    )

    if (
        not current_user.is_active
        or current_user.auth_version != user.auth_version
        or current_user.password != user.password
    ):
        raise AuthenticationFailed("لطفاً دوباره وارد حساب شوید.")

    session = AuthSession.objects.select_for_update().filter(
        id=session_id,
        user=current_user,
        revoked_at__isnull=True,
        expires_at__gt=django_timezone.now(),
    ).first()

    if session is None:
        raise AuthenticationFailed("نشست شما معتبر نیست.")

    current_user.set_password(new_password)
    current_user.must_change_password = False
    current_user.auth_version += 1

    current_user.save(
        update_fields=[
            "password",
            "must_change_password",
            "auth_version",
        ]
    )

    revoke_all_sessions(current_user)