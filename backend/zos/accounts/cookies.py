from django.conf import settings
from django.utils import timezone


def set_auth_cookies(response, access, refresh, expires_at=None):
    access_age = int(
        settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()
    )

    refresh_age = int(
        settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()
    )

    if expires_at is not None:
        remaining = expires_at - timezone.now()
        refresh_age = max(0, int(remaining.total_seconds()))
        access_age = min(access_age, refresh_age)

    response.set_cookie(
        key="access_token",
        value=access,
        max_age=access_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh,
        max_age=refresh_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/v1/auth/",
    )


def clear_auth_cookies(response):
    response.delete_cookie(
        key="access_token",
        path="/api/",
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )

    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth/",
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )