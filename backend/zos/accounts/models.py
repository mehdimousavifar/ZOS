from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone
import uuid
from django.conf import settings

class Role(models.TextChoices):
    SALES = "sales", "فروش"
    FACTORY = "factory", "کارخانه"
    MANAGER = "manager", "مدیر"
    WAREHOUSE = "warehouse", "انباردار"


class UserManager(BaseUserManager):
    def create_user(
        self,
        username,
        display_name,
        role,
        password=None,
        **extra_fields,
    ):
        user = self.model(
            username=username.strip(),
            display_name=display_name.strip(),
            role=role,
            **extra_fields,
        )

        user.set_password(password)
        user.full_clean()
        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        username,
        display_name,
        role,
        password=None,
        **extra_fields,
    ):
        extra_fields.update(
            is_staff=True,
            is_superuser=True,
            must_change_password=False,
        )

        return self.create_user(
            username=username,
            display_name=display_name,
            role=role,
            password=password,
            **extra_fields,
        )

class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=150, unique=True)

    display_name = models.CharField(max_length=150)

    role = models.CharField(
        max_length=12,
        choices=Role.choices,
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    must_change_password = models.BooleanField(default=True)

    auth_version = models.PositiveBigIntegerField(
        default=1,
        editable=False,
    )

    date_joined = models.DateTimeField(
        default=timezone.now,
        editable=False,
    )

    objects = UserManager()

    USERNAME_FIELD = "username"

    REQUIRED_FIELDS = ["display_name", "role"]

    class Meta:

        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="valid_user_role",
            ),
            models.CheckConstraint(
                condition=models.Q(auth_version__gte=1),
                name="positive_auth_version",
            ),
        ]

    def __str__(self):
        return self.display_name

class AuthSession(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="auth_sessions",
    )

    auth_version = models.PositiveBigIntegerField()

    refresh_jti_hash = models.BinaryField(
        max_length=32,
        unique=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField()

    revoked_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.user.id} - {self.id}"


class AdminAuditEvent(models.Model):

    class Action(models.TextChoices):
        CREATE_USER = "create_user", "ایجاد کاربر"
        UPDATE_USER = "update_user", "ویرایش کاربر"
        ROLE_CHANGE = "role_change", "تغییر نقش"
        DISABLE = "disable", "غیرفعال‌سازی"
        ENABLE = "enable", "فعال‌سازی"
        RESET_PASSWORD = "reset_password", "بازنشانی رمز عبور"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="performed_admin_actions",
    )

    target = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_admin_actions",
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.actor_id} - {self.action} - {self.target_id}"