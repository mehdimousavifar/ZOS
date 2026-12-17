from django.urls import path

from .views import CsrfTokenView, MeView


app_name = "accounts"

urlpatterns = [
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("me/", MeView.as_view(), name="me"),
]