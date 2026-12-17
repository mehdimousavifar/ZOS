from rest_framework.response import Response
from rest_framework.views import APIView
from django.middleware.csrf import get_token
from rest_framework.permissions import AllowAny, IsAuthenticated

from .serializers import UserSerializer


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