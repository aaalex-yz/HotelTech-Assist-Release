
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import (
    AccountSecurityEvent,
    Role,
    User,
)
from accounts.permissions import Roles


GENERIC_LOGIN_MESSAGE = (
    "Unable to sign in. Please check your credentials. "
    "If you continue to have trouble accessing your account, "
    "contact your Manager or Administrator."
)


class SecurityManagementTests(TestCase):

    def setUp(self):
        self.staff_role = Role.objects.create(
            role_name=Roles.STAFF,
        )

        self.technician_role = Role.objects.create(
            role_name=Roles.TECHNICIAN,
        )

        self.manager_role = Role.objects.create(
            role_name=Roles.MANAGER,
        )

        self.admin_role = Role.objects.create(
            role_name=Roles.ADMINISTRATOR,
        )

        self.staff = self.create_user(
            "security_staff",
            "security_staff@test.com",
            self.staff_role,
        )

        self.technician = self.create_user(
            "security_technician",
            "security_technician@test.com",
            self.technician_role,
        )

        self.manager = self.create_user(
            "security_manager",
            "security_manager@test.com",
            self.manager_role,
        )

        self.other_manager = self.create_user(
            "security_manager_target",
            "security_manager_target@test.com",
            self.manager_role,
        )

        self.admin = self.create_user(
            "security_admin",
            "security_admin@test.com",
            self.admin_role,
        )

        self.other_admin = self.create_user(
            "security_admin_target",
            "security_admin_target@test.com",
            self.admin_role,
        )

        self.login_url = reverse("login")
        self.dashboard_url = reverse("security_dashboard")

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            work_email=email,
            password="TestPassword123!",
            role=role,
        )

    def lock_account(self, user):
        user.is_locked = True
        user.failed_login_attempts = 5
        user.locked_at = timezone.now()

        user.save(
            update_fields=[
                "is_locked",
                "failed_login_attempts",
                "locked_at",
            ],
        )

    def unlock_url(self, user):
        return reverse(
            "unlock_account",
            args=[user.pk],
        )

    # SEC-M01: Manager and Administrator can view security management.

    def test_manager_and_admin_can_view_security_dashboard(self):
        self.lock_account(self.staff)

        for user in (self.manager, self.admin):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    self.dashboard_url,
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Account Security")
                self.assertContains(response, self.staff.username)

    # SEC-M02: Staff and Technicians cannot view the dashboard.

    def test_staff_and_technicians_cannot_view_security_dashboard(self):
        for user in (self.staff, self.technician):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    self.dashboard_url,
                )

                self.assertEqual(response.status_code, 403)

    # SEC-M03: Manager can unlock Staff and Technician accounts.

    def test_manager_can_unlock_staff_and_technician_accounts(self):
        targets = (self.staff, self.technician)

        self.client.force_login(self.manager)

        for target in targets:
            with self.subTest(account=target.username):
                self.lock_account(target)

                response = self.client.post(
                    self.unlock_url(target),
                    {
                        "reason": "Identity verified with the employee.",
                    },
                    REMOTE_ADDR="192.0.2.10",
                    HTTP_USER_AGENT="SecurityManagementTest/1.0",
                )

                self.assertEqual(response.status_code, 302)

                target.refresh_from_db()

                self.assertFalse(target.is_locked)
                self.assertEqual(target.failed_login_attempts, 0)
                self.assertIsNone(target.locked_at)

                event = AccountSecurityEvent.objects.get(
                    account=target,
                    event_type=(
                        AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED
                    ),
                )

                self.assertEqual(event.actor, self.manager)
                self.assertEqual(
                    event.ip_address,
                    "192.0.2.10",
                )
                self.assertIn(
                    "Identity verified with the employee.",
                    event.details,
                )

    # SEC-M04: Manager cannot unlock Manager or Administrator accounts.

    def test_manager_cannot_unlock_manager_or_admin_accounts(self):
        targets = (
            self.other_manager,
            self.other_admin,
        )

        self.client.force_login(self.manager)

        for target in targets:
            with self.subTest(account=target.username):
                self.lock_account(target)

                response = self.client.post(
                    self.unlock_url(target),
                    {
                        "reason": "Attempted administrative recovery.",
                    },
                )

                self.assertEqual(response.status_code, 403)

                target.refresh_from_db()

                self.assertTrue(target.is_locked)

                self.assertFalse(
                    AccountSecurityEvent.objects.filter(
                        account=target,
                        event_type=(
                            AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED
                        ),
                    ).exists()
                )

    # SEC-M05: Administrator can unlock Manager and Administrator accounts.

    def test_admin_can_unlock_manager_and_admin_accounts(self):
        targets = (
            self.other_manager,
            self.other_admin,
        )

        self.client.force_login(self.admin)

        for target in targets:
            with self.subTest(account=target.username):
                self.lock_account(target)

                response = self.client.post(
                    self.unlock_url(target),
                    {
                        "reason": "Administrator reviewed the account.",
                    },
                )

                self.assertEqual(response.status_code, 302)

                target.refresh_from_db()

                self.assertFalse(target.is_locked)
                self.assertEqual(target.failed_login_attempts, 0)

                self.assertTrue(
                    AccountSecurityEvent.objects.filter(
                        account=target,
                        actor=self.admin,
                        event_type=(
                            AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED
                        ),
                    ).exists()
                )

    # SEC-M06: An unlock reason is mandatory.

    def test_unlock_requires_a_valid_reason(self):
        self.lock_account(self.staff)

        self.client.force_login(self.manager)

        response = self.client.post(
            self.unlock_url(self.staff),
            {"reason": "Fixed."},
        )

        self.assertEqual(response.status_code, 302)

        self.staff.refresh_from_db()

        self.assertTrue(self.staff.is_locked)

        self.assertFalse(
            AccountSecurityEvent.objects.filter(
                account=self.staff,
                event_type=(
                    AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED
                ),
            ).exists()
        )

    # SEC-M07: Login errors are generic for invalid and locked accounts.

    def test_login_errors_are_generic(self):
        invalid_response = self.client.post(
            self.login_url,
            {
                "username": self.staff.username,
                "password": "IncorrectPassword123!",
            },
        )

        self.assertEqual(invalid_response.status_code, 200)

        self.assertContains(
            invalid_response,
            GENERIC_LOGIN_MESSAGE,
        )

        self.lock_account(self.staff)

        locked_response = self.client.post(
            self.login_url,
            {
                "username": self.staff.username,
                "password": "TestPassword123!",
            },
        )

        self.assertEqual(locked_response.status_code, 200)

        self.assertContains(
            locked_response,
            GENERIC_LOGIN_MESSAGE,
        )

        self.assertNotContains(
            locked_response,
            "Please enter a correct username and password",
        )

    # SEC-M08: Security event filters narrow the audit history.

    def test_security_event_filters(self):
        AccountSecurityEvent.objects.create(
            account=self.staff,
            event_type=AccountSecurityEvent.EventType.LOGIN_FAILED,
            username_attempted=self.staff.username,
            details="Invalid credentials.",
        )

        AccountSecurityEvent.objects.create(
            account=self.manager,
            event_type=AccountSecurityEvent.EventType.LOGIN_FAILED,
            username_attempted=self.manager.username,
            details="Invalid credentials.",
        )

        AccountSecurityEvent.objects.create(
            account=self.staff,
            event_type=AccountSecurityEvent.EventType.ACCOUNT_LOCKED,
            username_attempted=self.staff.username,
            details="Account locked.",
        )

        self.client.force_login(self.manager)

        response = self.client.get(
            self.dashboard_url,
            {
                "event_type": "LOGIN_FAILED",
                "username": self.staff.username,
            },
        )

        self.assertEqual(response.status_code, 200)

        events = list(response.context["events"])

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0].event_type,
            AccountSecurityEvent.EventType.LOGIN_FAILED,
        )
        self.assertEqual(
            events[0].account,
            self.staff,
        )
