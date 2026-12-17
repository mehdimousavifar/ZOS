from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connections
from django.test import TransactionTestCase
from django.test.testcases import skipUnlessDBFeature

from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import Role, User
from .user_services import update_user_by_manager


@skipUnlessDBFeature("has_select_for_update")
class ManagerConcurrencyTests(TransactionTestCase):

    def setUp(self):
        self.manager_a = User.objects.create_user(
            username="manager_a",
            display_name="مدیر اول",
            role=Role.MANAGER,
            password="TestPassword123!",
            must_change_password=False,
        )

        self.manager_b = User.objects.create_user(
            username="manager_b",
            display_name="مدیر دوم",
            role=Role.MANAGER,
            password="TestPassword123!",
            must_change_password=False,
        )

    def test_two_managers_cannot_disable_each_other(self):
        barrier = Barrier(2)

        def disable_manager(actor, target):
            try:
                barrier.wait(timeout=10)

                update_user_by_manager(
                    actor=actor,
                    user_id=target.pk,
                    data={"is_active": False},
                )

                return True

            except (PermissionDenied, ValidationError):
                return False

            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                disable_manager,
                self.manager_a,
                self.manager_b,
            )

            second = executor.submit(
                disable_manager,
                self.manager_b,
                self.manager_a,
            )

            results = [first.result(), second.result()]

        self.assertEqual(results.count(True), 1)

        active_managers = User.objects.filter(
            role=Role.MANAGER,
            is_active=True,
        ).count()

        self.assertEqual(active_managers, 1)