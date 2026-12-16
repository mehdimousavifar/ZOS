from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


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