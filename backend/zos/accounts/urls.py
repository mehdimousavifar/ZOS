from django.urls import path

from .views import (
    ChangePasswordView,
    CsrfTokenView,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    ResetPasswordView,
    UserDetailView,
    UserListCreateView,
)


app_name = "accounts"

urlpatterns = [
    # Authentication
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", RefreshView.as_view(), name="refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),

    path(
        "auth/change-password/",
        ChangePasswordView.as_view(),
        name="change-password",
    ),

    # Current user
    path("me/", MeView.as_view(), name="me"),

    # User management
    path(
        "users/",
        UserListCreateView.as_view(),
        name="user-list",
    ),

    path(
        "users/<int:pk>/",
        UserDetailView.as_view(),
        name="user-detail",
    ),

    path(
        "users/<int:pk>/reset-password/",
        ResetPasswordView.as_view(),
        name="reset-password",
    ),
]