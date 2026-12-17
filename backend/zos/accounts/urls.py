from django.urls import path

from .views import CsrfTokenView, LoginView, MeView


app_name = "accounts"

urlpatterns = [
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("me/", MeView.as_view(), name="me"),
]