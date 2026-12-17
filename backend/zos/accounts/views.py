from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .cookies import set_auth_cookies
from .serializers import LoginSerializer, UserSerializer
from .services import change_password, create_auth_session

from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed

from .cookies import clear_auth_cookies, set_auth_cookies
from .services import create_auth_session, refresh_auth_session

from .services import (
    create_auth_session,
    refresh_auth_session,
    revoke_auth_session,
)

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    UserSerializer,
)
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)

        return Response(serializer.data)


class CsrfTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        csrf_token = get_token(request)

        response = Response({
            "csrfToken": csrf_token,
        })

        response["Cache-Control"] = "no-store"

        return response


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        result = create_auth_session(user)

        rotate_token(request)

        response = Response({
            "user": UserSerializer(result["user"]).data,
            "csrfToken": get_token(request),
        })

        set_auth_cookies(
            response=response,
            access=result["access"],
            refresh=result["refresh"],
        )

        response["Cache-Control"] = "no-store"

        return response


@method_decorator(csrf_protect, name="dispatch")
class RefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get("refresh_token")

        if not raw_refresh:
            return Response(
                {"detail": "توکن تمدید یافت نشد."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            result = refresh_auth_session(raw_refresh)

        except AuthenticationFailed:
            return Response(
                {"detail": "لطفاً دوباره وارد حساب شوید."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        response = Response({
            "detail": "توکن با موفقیت تمدید شد.",
        })

        set_auth_cookies(
            response=response,
            access=result["access"],
            refresh=result["refresh"],
            expires_at=result["expires_at"],
        )

        response["Cache-Control"] = "no-store"

        return response


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get("refresh_token")
        raw_access = request.COOKIES.get("access_token")

        revoke_auth_session(raw_refresh, raw_access)

        response = Response(
            status=status.HTTP_204_NO_CONTENT,
        )

        clear_auth_cookies(response)

        response["Cache-Control"] = "no-store"

        return response


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        change_password(
            user=request.user,
            new_password=serializer.validated_data["new_password"],
            session_id=request.auth["session_id"],
        )

        response = Response({
            "detail": "رمز عبور با موفقیت تغییر کرد. دوباره وارد شوید."
        })

        clear_auth_cookies(response)

        response["Cache-Control"] = "no-store"

        return response