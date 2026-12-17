from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from unittest.mock import patch

from django.core.cache.backends.locmem import LocMemCache

from .throttles import LoginThrottle

from .models import AdminAuditEvent, AuthSession, Role, User


class AuthenticationTests(APITestCase):

    def setUp(self):

        test_cache = LocMemCache("authentication-tests", {})
        test_cache.clear()
        self.enterContext(patch.object(LoginThrottle, "cache", test_cache))
        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            username="test_sales",
            display_name="فروشنده آزمایشی",
            role=Role.SALES,
            password=self.password,
            must_change_password=False,
        )

        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.refresh_url = reverse("accounts:refresh")
        self.me_url = reverse("accounts:me")
        self.change_password_url = reverse("accounts:change-password")

    def test_anonymous_user_cannot_access_me(self):
        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def login(self):
        return self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
        )
    def test_login_success(self):
        response = self.login()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

        self.assertEqual(
            response.data["user"]["id"],
            self.user.id,
        )

        self.assertEqual(
            AuthSession.objects.count(),
            1,
        )
    def test_login_with_wrong_password(self):
        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "WrongPassword",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            AuthSession.objects.count(),
            0,
        )
    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.login()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertFalse(AuthSession.objects.exists())
    def test_authenticated_user_can_access_me(self):
        self.login()

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["username"],
            self.user.username,
        )

        self.assertNotIn("password", response.data)
        self.assertNotIn("auth_version", response.data)
        self.assertNotIn("is_superuser", response.data)
    def test_refresh_rotates_tokens(self):
        self.login()

        old_access = self.client.cookies["access_token"].value
        old_refresh = self.client.cookies["refresh_token"].value

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotEqual(
            old_access,
            response.cookies["access_token"].value,
        )

        self.assertNotEqual(
            old_refresh,
            response.cookies["refresh_token"].value,
        )
    def test_old_refresh_token_cannot_be_reused(self):
        self.login()

        old_refresh = self.client.cookies["refresh_token"].value

        first_response = self.client.post(self.refresh_url)

        self.assertEqual(first_response.status_code, 200)

        self.client.cookies["refresh_token"] = old_refresh

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout_revokes_session(self):
        self.login()

        access_token = self.client.cookies["access_token"].value

        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        session = AuthSession.objects.get(user=self.user)

        self.assertIsNotNone(session.revoked_at)

        self.client.cookies["access_token"] = access_token

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_change_password(self):
        self.login()

        old_version = self.user.auth_version
        new_password = "NewStrongPassword456!"

        response = self.client.post(
            self.change_password_url,
            {
                "current_password": self.password,
                "new_password": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(new_password)
        )

        self.assertFalse(
            self.user.check_password(self.password)
        )

        self.assertEqual(
            self.user.auth_version,
            old_version + 1,
        )

        self.assertFalse(self.user.must_change_password)

        self.assertFalse(
            self.user.auth_sessions.filter(
                revoked_at__isnull=True,
            ).exists()
        )

    def test_login_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)

        response = client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_login_with_valid_csrf(self):
        client = APIClient(enforce_csrf_checks=True)

        csrf_response = client.get(
            reverse("accounts:csrf")
        )

        csrf_token = csrf_response.data["csrfToken"]

        response = client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.cookies["access_token"]["httponly"]
        )

        self.assertTrue(
            response.cookies["refresh_token"]["httponly"]
        )

    def test_change_password_with_wrong_current_password(self):
        self.login()

        old_version = self.user.auth_version

        response = self.client.post(
            self.change_password_url,
            {
                "current_password": "WrongPassword",
                "new_password": "NewStrongPassword456!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.password)
        )

        self.assertEqual(
            self.user.auth_version,
            old_version,
        )


class UserManagementTests(APITestCase):

    def setUp(self):
        self.manager = User.objects.create_user(
            username="manager_test",
            display_name="مدیر آزمایشی",
            role=Role.MANAGER,
            password="TestPassword123!",
            must_change_password=False,
        )

        self.sales = User.objects.create_user(
            username="sales_test",
            display_name="فروشنده آزمایشی",
            role=Role.SALES,
            password="TestPassword123!",
            must_change_password=False,
        )

        self.users_url = reverse("accounts:user-list")

        self.sales_url = reverse(
            "accounts:user-detail",
            kwargs={"pk": self.sales.pk},
        )



    def test_manager_can_list_users(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(self.users_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_sales_cannot_list_users(self):
        self.client.force_authenticate(user=self.sales)

        response = self.client.get(self.users_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_can_create_user(self):
        self.client.force_authenticate(user=self.manager)

        data = {
            "username": "factory_test",
            "display_name": "کارشناس کارخانه",
            "role": Role.FACTORY,
            "password": "FactoryPassword123!",
        }

        response = self.client.post(
            self.users_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = User.objects.get(username="factory_test")

        self.assertEqual(user.role, Role.FACTORY)
        self.assertTrue(user.must_change_password)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)

        self.assertTrue(
            user.check_password(data["password"])
        )

        self.assertNotIn("password", response.data)

    def test_manager_cannot_grant_superuser_access(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            self.sales_url,
            {"is_superuser": True},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.sales.refresh_from_db()

        self.assertFalse(self.sales.is_superuser)

    def test_last_manager_cannot_be_disabled(self):
        self.client.force_authenticate(user=self.manager)

        url = reverse(
            "accounts:user-detail",
            kwargs={"pk": self.manager.pk},
        )

        response = self.client.patch(
            url,
            {"is_active": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.manager.refresh_from_db()

        self.assertTrue(self.manager.is_active)

    def test_manager_with_temporary_password_is_blocked(self):
        self.manager.must_change_password = True

        self.manager.save(
            update_fields=["must_change_password"]
        )

        self.client.force_authenticate(user=self.manager)

        response = self.client.get(self.users_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_role_change_creates_audit_event(self):
        self.client.force_authenticate(user=self.manager)

        old_version = self.sales.auth_version

        response = self.client.patch(
            self.sales_url,
            {"role": Role.FACTORY},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.sales.refresh_from_db()

        self.assertEqual(self.sales.role, Role.FACTORY)

        self.assertEqual(
            self.sales.auth_version,
            old_version + 1,
        )

        self.assertTrue(
            AdminAuditEvent.objects.filter(
                actor=self.manager,
                target=self.sales,
                action=AdminAuditEvent.Action.ROLE_CHANGE,
            ).exists()
        )

    def test_users_pagination(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            self.users_url,
            {"page_size": 1},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 2)

        self.assertEqual(len(response.data["results"]), 1)

        self.assertIsNotNone(response.data["next"])

        self.assertIsNone(response.data["previous"])

    def test_search_users_by_username(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            self.users_url,
            {"search": "sales"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 1)

        user = response.data["results"][0]

        self.assertEqual(
            user["username"],
            self.sales.username,
        )


 

    def test_order_users_by_username(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            self.users_url,
            {"ordering": "username"},
        )

        self.assertEqual(response.status_code, 200)

        users = response.data["results"]

        self.assertEqual(
            users[0]["username"],
            "manager_test",
        )

        self.assertEqual(
            users[1]["username"],
            "sales_test",
        )

    def test_manager_can_reset_user_password(self):
        self.client.force_authenticate(user=self.manager)

        url = reverse(
            "accounts:reset-password",
            kwargs={"pk": self.sales.pk},
        )

        new_password = "NewTemporaryPassword456!"
        old_version = self.sales.auth_version

        response = self.client.post(
            url,
            {"new_password": new_password},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.sales.refresh_from_db()

        self.assertTrue(
            self.sales.check_password(new_password)
        )

        self.assertTrue(self.sales.must_change_password)

        self.assertEqual(
            self.sales.auth_version,
            old_version + 1,
        )

        self.assertTrue(
            AdminAuditEvent.objects.filter(
                actor=self.manager,
                target=self.sales,
                action=AdminAuditEvent.Action.RESET_PASSWORD,
            ).exists()
        )

    def test_manager_cannot_reset_superuser_password(self):
        admin = User.objects.create_superuser(
            username="technical_admin",
            display_name="مدیر فنی",
            role=Role.MANAGER,
            password="AdminPassword123!",
        )

        self.client.force_authenticate(user=self.manager)

        url = reverse(
            "accounts:reset-password",
            kwargs={"pk": admin.pk},
        )

        response = self.client.post(
            url,
            {"new_password": "NewTemporaryPassword456!"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        admin.refresh_from_db()

        self.assertTrue(
            admin.check_password("AdminPassword123!")
        )

    def test_manager_cannot_delete_user(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.delete(self.sales_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertTrue(
            User.objects.filter(pk=self.sales.pk).exists()
        )


    def test_old_token_is_invalid_after_reactivation(self):
        sales_client = APIClient()

        login_response = sales_client.post(
            reverse("accounts:login"),
            {
                "username": self.sales.username,
                "password": "TestPassword123!",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)

        self.client.force_authenticate(user=self.manager)

        disable_response = self.client.patch(
            self.sales_url,
            {"is_active": False},
            format="json",
        )

        self.assertEqual(disable_response.status_code, 200)

        enable_response = self.client.patch(
            self.sales_url,
            {"is_active": True},
            format="json",
        )

        self.assertEqual(enable_response.status_code, 200)

        response = sales_client.get(
            reverse("accounts:me")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )



class LoginThrottleTests(APITestCase):

    def test_login_request_limit(self):
        url = reverse("accounts:login")

        data = {
            "username": "unknown_user",
            "password": "WrongPassword",
        }

        test_cache = LocMemCache("login-throttle-test", {})
        test_cache.clear()

        with (
            patch.dict(LoginThrottle.THROTTLE_RATES, {"login": "2/minute"}),
            patch.object(LoginThrottle, "cache", test_cache),
        ):
            first = self.client.post(url, data, format="json")
            second = self.client.post(url, data, format="json")
            third = self.client.post(url, data, format="json")

        self.assertEqual(first.status_code, 400)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(third.status_code, 429)