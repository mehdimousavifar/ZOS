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

from rest_framework.filters import OrderingFilter, SearchFilter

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

from django.shortcuts import get_object_or_404
from rest_framework import generics

from .models import User
from .permissions import HasChangedPassword, IsManager

from .throttles import LoginThrottle

from .serializers import (
    AdminUserSerializer,
    ChangePasswordSerializer,
    CreateUserSerializer,
    LoginSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)



from .user_services import (
    create_user_by_manager,
    reset_user_password,
    update_user_by_manager,
)


from drf_spectacular.utils import extend_schema, extend_schema_view

from .schema import (
    CsrfResponseSerializer,
    LoginResponseSerializer,
    MessageResponseSerializer,
)




class MeView(APIView):
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
    tags=["Accounts"],
    summary="دریافت اطلاعات کاربر جاری",
    responses={200: UserSerializer},
    )
    def get(self, request):
        serializer = UserSerializer(request.user)

        return Response(serializer.data)


class CsrfTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


    @extend_schema(
    tags=["Authentication"],
    summary="دریافت CSRF Token",
    responses={200: CsrfResponseSerializer},
    )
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
    throttle_classes = [LoginThrottle]


    @extend_schema(
    tags=["Authentication"],
    summary="ورود به سیستم",
    description="ورود با نام کاربری و رمز عبور و دریافت JWT در Cookie.",
    request=LoginSerializer,
    responses={
        200: LoginResponseSerializer,
        400: None,
        403: None,
        429: None,
    },
    )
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



    @extend_schema(
    tags=["Authentication"],
    summary="تمدید توکن‌های ورود",
    request=None,
    responses={
        200: MessageResponseSerializer,
        401: MessageResponseSerializer,
    },
    )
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


    @extend_schema(
    tags=["Authentication"],
    summary="خروج از سیستم",
    request=None,
    responses={204: None},
    )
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



    @extend_schema(
    tags=["Authentication"],
    summary="تغییر رمز عبور",
    request=ChangePasswordSerializer,
    responses={
        200: MessageResponseSerializer,
    },
    )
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


@extend_schema_view(
    get=extend_schema(
        tags=["User Management"],
        summary="دریافت لیست کاربران",
    ),
    post=extend_schema(
        tags=["User Management"],
        summary="ایجاد کاربر جدید",
    ),
)
class UserListCreateView(generics.ListCreateAPIView):
    permission_classes = [
        IsAuthenticated,
        HasChangedPassword,
        IsManager,
    ]

    filter_backends = [SearchFilter, OrderingFilter]

    search_fields = ["username", "display_name"]

    ordering_fields = [
        "id",
        "username",
        "display_name",
        "date_joined",
    ]

    ordering = ["-date_joined", "-id"]

    queryset = User.objects.order_by("-date_joined", "-id")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CreateUserSerializer

        return AdminUserSerializer

    def perform_create(self, serializer):
        create_user_by_manager(
            actor=self.request.user,
            serializer=serializer,
        )


@extend_schema_view(
    get=extend_schema(
        tags=["User Management"],
        summary="دریافت اطلاعات یک کاربر",
    ),
    patch=extend_schema(
        tags=["User Management"],
        summary="ویرایش اطلاعات کاربر",
    ),
)
class UserDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [
        IsAuthenticated,
        HasChangedPassword,
        IsManager,
    ]

    queryset = User.objects.all()
    serializer_class = AdminUserSerializer

    http_method_names = ["get", "patch", "head", "options"]

    def perform_update(self, serializer):
        user = update_user_by_manager(
            actor=self.request.user,
            user_id=serializer.instance.id,
            data=serializer.validated_data,
        )

        serializer.instance = user


class ResetPasswordView(APIView):
    permission_classes = [
        IsAuthenticated,
        HasChangedPassword,
        IsManager,
    ]
    
    
    @extend_schema(
    tags=["User Management"],
    summary="بازنشانی رمز عبور کاربر",
    request=ResetPasswordSerializer,
    responses={
        200: MessageResponseSerializer,
    },
    )
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)

        serializer = ResetPasswordSerializer(
            data=request.data,
            context={"user": user},
        )

        serializer.is_valid(raise_exception=True)

        reset_user_password(
            actor=request.user,
            user_id=user.id,
            new_password=serializer.validated_data["new_password"],
        )

        return Response({
            "detail": "رمز عبور کاربر با موفقیت بازنشانی شد."
        })