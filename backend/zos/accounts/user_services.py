from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import AdminAuditEvent, Role, User



def log_admin_action(actor, target, action):
    AdminAuditEvent.objects.create(
        actor=actor,
        target=target,
        action=action,
    )


def lock_active_managers(actor):
    managers = list(
        User.objects.select_for_update()
        .filter(
            role=Role.MANAGER,
            is_active=True,
        )
        .order_by("id")
    )

    for manager in managers:
        if (
            manager.id == actor.id
            and manager.auth_version == actor.auth_version
        ):
            return managers

    raise PermissionDenied("دسترسی مدیریتی شما معتبر نیست.")


@transaction.atomic
def create_user_by_manager(actor, serializer):
    lock_active_managers(actor)

    username = serializer.validated_data["username"]

    if User.objects.filter(username=username).exists():
        raise ValidationError({
            "username": "این نام کاربری قبلاً استفاده شده است."
        })

    user = serializer.save()

    log_admin_action(
        actor,
        user,
        AdminAuditEvent.Action.CREATE_USER,
    )

    return user



@transaction.atomic
def update_user_by_manager(actor, user_id, data):
    managers = lock_active_managers(actor)

    user = get_object_or_404(
        User.objects.select_for_update(),
        pk=user_id,
    )

    if user.is_superuser or user.is_staff:
        raise PermissionDenied(
            "ویرایش حساب فنی مجاز نیست."
        )

    new_role = data.get("role", user.role)
    new_active = data.get("is_active", user.is_active)
    new_name = data.get("display_name", user.display_name)

    role_changed = new_role != user.role
    active_changed = new_active != user.is_active
    name_changed = new_name != user.display_name

    if not (role_changed or active_changed or name_changed):
        return user

    is_active_manager = (
        user.role == Role.MANAGER and user.is_active
    )

    if is_active_manager and len(managers) == 1:
        if new_role != Role.MANAGER or not new_active:
            raise ValidationError(
                "آخرین مدیر فعال باید حفظ شود."
            )

    user.display_name = new_name
    user.role = new_role
    user.is_active = new_active

    if role_changed or active_changed:
        user.auth_version += 1

        user.auth_sessions.filter(
            revoked_at__isnull=True,
        ).update(
            revoked_at=timezone.now(),
        )

    user.save(
        update_fields=[
            "display_name",
            "role",
            "is_active",
            "auth_version",
        ]
    )

    if name_changed:
        log_admin_action(
            actor,
            user,
            AdminAuditEvent.Action.UPDATE_USER,
        )

    if role_changed:
        log_admin_action(
            actor,
            user,
            AdminAuditEvent.Action.ROLE_CHANGE,
        )

    if active_changed:
        action = (
            AdminAuditEvent.Action.ENABLE
            if user.is_active
            else AdminAuditEvent.Action.DISABLE
        )

        log_admin_action(actor, user, action)

    return user



@transaction.atomic
def reset_user_password(actor, user_id, new_password):
    lock_active_managers(actor)

    user = get_object_or_404(
        User.objects.select_for_update(),
        pk=user_id,
    )

    if user.is_superuser or user.is_staff:
        raise PermissionDenied(
            "بازنشانی رمز حساب فنی مجاز نیست."
        )

    if actor.id == user.id:
        raise ValidationError(
            "برای تغییر رمز خود از بخش تغییر رمز استفاده کنید."
        )

    user.set_password(new_password)
    user.must_change_password = True
    user.auth_version += 1

    user.save(
        update_fields=[
            "password",
            "must_change_password",
            "auth_version",
        ]
    )

    user.auth_sessions.filter(
        revoked_at__isnull=True,
    ).update(
        revoked_at=timezone.now(),
    )

    log_admin_action(
        actor,
        user,
        AdminAuditEvent.Action.RESET_PASSWORD,
    )