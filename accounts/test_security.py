from datetime import timedelta

from django.contrib.auth import SESSION_KEY
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import (
    AccountSecurityEvent,
    Role,
    User,
)
from accounts.permissions import Roles
from accounts.security import MAX_LOGIN_REQUESTS_PER_IP


class LoginSecurityTests(TestCase):

    def setUp(self):
        self.staff_role = Role.objects.create(
            role_name=Roles.STAFF,
        )

        self.user = User.objects.create_user(
            username="security_test_user",
            work_email="security_test@hoteltechassist.com.au",
            password="TestPassword123!",
            role=self.staff_role,
        )

        self.login_url = reverse("login")
        self.correct_password = "TestPassword123!"

    def submit_login(self, username=None, password=None):
        return self.client.post(
            self.login_url,
            {
                "username": username or self.user.username,
                "password": (
                    self.correct_password
                    if password is None
                    else password
                ),
            },
        )

    def fail_login(self, attempts=1):
        for _ in range(attempts):
            self.submit_login(password="IncorrectPassword123!")

    def create_login_attempt_events(self, ip_address, count):
        AccountSecurityEvent.objects.bulk_create([
            AccountSecurityEvent(
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_ATTEMPT
                ),
                username_attempted="synthetic_user",
                ip_address=ip_address,
                details="Synthetic rate-limit test request.",
            )
            for _ in range(count)
        ])

    # SEC01: Failed login attempts are recorded.

    def test_failed_login_increments_attempt_counter(self):
        self.submit_login(password="IncorrectPassword123!")

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.failed_login_attempts,
            1,
        )

        self.assertEqual(
            AccountSecurityEvent.objects.filter(
                account=self.user,
                event_type=AccountSecurityEvent.EventType.LOGIN_FAILED,
            ).count(),
            1,
        )

    # SEC02: Account is locked after five consecutive failures.

    def test_account_locks_after_five_failed_attempts(self):
        self.fail_login(attempts=5)

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.failed_login_attempts,
            5,
        )

        self.assertTrue(self.user.is_locked)
        self.assertIsNotNone(self.user.locked_at)

        self.assertEqual(
            AccountSecurityEvent.objects.filter(
                account=self.user,
                event_type=AccountSecurityEvent.EventType.ACCOUNT_LOCKED,
            ).count(),
            1,
        )

    # SEC03: Locked accounts cannot authenticate with correct credentials.

    def test_locked_account_rejects_correct_password(self):
        self.fail_login(attempts=5)

        response = self.submit_login(
            password=self.correct_password,
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.user.is_locked)

        self.assertNotIn(
            SESSION_KEY,
            self.client.session,
        )

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                account=self.user,
                event_type=AccountSecurityEvent.EventType.LOGIN_BLOCKED,
            ).exists()
        )

    # SEC04: Successful authentication resets consecutive failures.

    def test_successful_login_resets_failed_attempts(self):
        self.fail_login(attempts=3)

        response = self.submit_login(
            password=self.correct_password,
        )

        self.user.refresh_from_db()

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            self.user.failed_login_attempts,
            0,
        )

        self.assertFalse(self.user.is_locked)

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                account=self.user,
                event_type=AccountSecurityEvent.EventType.LOGIN_SUCCEEDED,
            ).exists()
        )

    # SEC05: Unknown usernames are audited without creating accounts.

    def test_unknown_username_is_recorded(self):
        self.submit_login(
            username="unknown_security_user",
            password="IncorrectPassword123!",
        )

        event = AccountSecurityEvent.objects.get(
            username_attempted="unknown_security_user",
            event_type=AccountSecurityEvent.EventType.LOGIN_FAILED,
        )

        self.assertIsNone(event.account)

        self.assertEqual(
            User.objects.filter(
                username="unknown_security_user"
            ).count(),
            0,
        )

    # SEC06: Further attempts do not increase an already locked counter.

    def test_locked_account_counter_does_not_increase(self):
        self.fail_login(attempts=5)

        self.submit_login(
            password="AnotherIncorrectPassword123!",
        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.failed_login_attempts,
            5,
        )

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                account=self.user,
                event_type=AccountSecurityEvent.EventType.LOGIN_BLOCKED,
            ).exists()
        )

    # SEC07: An existing session is terminated after account lockout.

    def test_locked_account_existing_session_is_terminated(self):
        login_response = self.submit_login(
            password=self.correct_password,
        )

        self.assertEqual(login_response.status_code, 302)

        self.assertIn(
            SESSION_KEY,
            self.client.session,
        )

        User.objects.filter(pk=self.user.pk).update(
            is_locked=True,
        )

        response = self.client.get(
            reverse("support:request_list"),
        )

        self.assertRedirects(
            response,
            self.login_url,
            fetch_redirect_response=False,
        )

        self.assertNotIn(
            SESSION_KEY,
            self.client.session,
        )

    # SEC08: Authenticated users are redirected away from login.

    def test_authenticated_user_visiting_login_is_redirected(self):
        self.client.force_login(self.user)

        response = self.client.get(self.login_url)

        self.assertRedirects(
            response,
            reverse("support:request_list"),
            fetch_redirect_response=False,
        )

        self.assertIn(
            SESSION_KEY,
            self.client.session,
        )

        # Verify the authenticated user can access the destination.
        support_response = self.client.get(
            reverse("support:request_list"),
        )

        self.assertEqual(
            support_response.status_code,
            200,
        )

    # SEC09: Anonymous users can still access the login page.

    def test_anonymous_user_can_access_login_page(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "registration/login.html",
        )

    # SEC10: Failed attempts older than 15 minutes expire.

    def test_failed_attempts_expire_outside_rolling_window(self):
        self.fail_login(attempts=4)

        old_timestamp = (
            timezone.now() - timedelta(minutes=16)
        )

        AccountSecurityEvent.objects.filter(
            account=self.user,
            event_type=(
                AccountSecurityEvent.EventType.LOGIN_FAILED
            ),
        ).update(
            created_at=old_timestamp,
        )

        response = self.submit_login(
            password="IncorrectPassword123!",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.failed_login_attempts,
            1,
        )

        self.assertFalse(self.user.is_locked)

    # SEC11: The 121st login submission within five minutes is throttled.

    def test_login_requests_are_throttled_after_limit(self):
        ip_address = "192.0.2.50"

        self.create_login_attempt_events(
            ip_address,
            MAX_LOGIN_REQUESTS_PER_IP,
        )

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "IncorrectPassword123!",
            },
            REMOTE_ADDR=ip_address,
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Unable to sign in.",
        )

        self.user.refresh_from_db()

        # The throttled request never reaches authentication.
        self.assertEqual(
            self.user.failed_login_attempts,
            0,
        )

        self.assertEqual(
            AccountSecurityEvent.objects.filter(
                ip_address=ip_address,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_THROTTLED
                ),
            ).count(),
            1,
        )

        # A second rejected request should not flood the audit log.
        self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "IncorrectPassword123!",
            },
            REMOTE_ADDR=ip_address,
        )

        self.assertEqual(
            AccountSecurityEvent.objects.filter(
                ip_address=ip_address,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_THROTTLED
                ),
            ).count(),
            1,
        )

    # SEC12: Request throttling expires after five minutes.

    def test_ip_throttle_expires_after_rolling_window(self):
        ip_address = "192.0.2.51"

        self.create_login_attempt_events(
            ip_address,
            MAX_LOGIN_REQUESTS_PER_IP,
        )

        expired_timestamp = (
            timezone.now() - timedelta(minutes=6)
        )

        AccountSecurityEvent.objects.filter(
            ip_address=ip_address,
            event_type=(
                AccountSecurityEvent.EventType.LOGIN_ATTEMPT
            ),
        ).update(
            created_at=expired_timestamp,
        )

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "IncorrectPassword123!",
            },
            REMOTE_ADDR=ip_address,
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.failed_login_attempts,
            1,
        )

        self.assertFalse(self.user.is_locked)

        self.assertFalse(
            AccountSecurityEvent.objects.filter(
                ip_address=ip_address,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_THROTTLED
                ),
            ).exists()
        )

    # SEC13: Rate limits are isolated between source IP addresses.

    def test_rate_limit_is_independent_for_each_source_ip(self):
        blocked_ip = "192.0.2.52"
        permitted_ip = "192.0.2.53"

        self.create_login_attempt_events(
            blocked_ip,
            MAX_LOGIN_REQUESTS_PER_IP,
        )

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "IncorrectPassword123!",
            },
            REMOTE_ADDR=permitted_ip,
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        # The second IP is not subject to the first IP's limit.
        self.assertEqual(
            self.user.failed_login_attempts,
            1,
        )

        self.assertFalse(
            AccountSecurityEvent.objects.filter(
                ip_address=permitted_ip,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_THROTTLED
                ),
            ).exists()
        )