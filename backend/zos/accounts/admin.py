from django.contrib import admin

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "username",
        "display_name",
        "role",
        "is_active",
        "date_joined",
    )

    list_filter = (
        "role",
        "is_active",
        "is_staff",
    )

    search_fields = (
        "username",
        "display_name",
    )

    ordering = ("-date_joined",)

    fields = (
        "username",
        "display_name",
        "role",
        "is_active",
        "is_staff",
        "is_superuser",
        "must_change_password",
        "date_joined",
        "last_login",
    )

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False