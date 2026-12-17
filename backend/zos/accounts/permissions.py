from rest_framework.permissions import BasePermission, IsAuthenticated

from .models import Role

class HasChangedPassword(BasePermission):
    message = "ابتدا رمز عبور خود را تغییر دهید."

    def has_permission(self, request, view):
        return not request.user.must_change_password

class IsManager(BasePermission):
    message = "فقط مدیر اجازه انجام این عملیات را دارد."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == Role.MANAGER
        )


ManagerAccess = IsAuthenticated & HasChangedPassword & IsManager