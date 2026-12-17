from rest_framework.permissions import BasePermission


class HasChangedPassword(BasePermission):
    message = "ابتدا رمز عبور خود را تغییر دهید."

    def has_permission(self, request, view):
        return not request.user.must_change_password