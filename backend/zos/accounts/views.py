from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .cookies import set_auth_cookies
from .serializers import LoginSerializer, UserSerializer
from .services import create_auth_session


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
