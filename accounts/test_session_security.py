
from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Role, User
from accounts.permissions import Roles


class SessionCookieSecurityTests(TestCase):

    def setUp(self):
        self.staff_role = Role.objects.create(
            role_name=Roles.STAFF,
        )

        self.user = User.objects.create_user(
            username="session_security_user",
            work_email="session_security@test.com",
            password="TestPassword123!",
            role=self.staff_role,
        )

        self.login_url = reverse("login")
        self.application_url = reverse("support:request_list")

    # SES01: Authenticated session cookies have secure attributes.

    def test_session_cookie_security_attributes(self):
        self.client.force_login(self.user)

        response = self.client.get(self.application_url)

        self.assertEqual(response.status_code, 200)

        session_cookie = response.cookies[
            settings.SESSION_COOKIE_NAME
        ]

        self.assertTrue(session_cookie["httponly"])
        self.assertEqual(
            session_cookie["samesite"],
            "Lax",
        )

        self.assertEqual(
            int(session_cookie["max-age"]),
            1800,
        )

    # SES02: CSRF cookie uses SameSite=Lax.

    def test_csrf_cookie_uses_samesite_lax(self):
        self.client.force_login(self.user)

        response = self.client.get(self.application_url)

        self.assertIn(
            settings.CSRF_COOKIE_NAME,
            response.cookies,
        )

        csrf_cookie = response.cookies[
            settings.CSRF_COOKIE_NAME
        ]

        self.assertEqual(
            csrf_cookie["samesite"],
            "Lax",
        )

    # SES03: Secure cookies are enabled when deployment requires HTTPS.

    @override_settings(
        SESSION_COOKIE_SECURE=True,
        CSRF_COOKIE_SECURE=True,
    )
    def test_secure_cookie_flags_when_https_is_enabled(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.application_url,
            secure=True,
        )

        self.assertEqual(response.status_code, 200)

        session_cookie = response.cookies[
            settings.SESSION_COOKIE_NAME
        ]

        csrf_cookie = response.cookies[
            settings.CSRF_COOKIE_NAME
        ]

        self.assertTrue(session_cookie["secure"])
        self.assertTrue(csrf_cookie["secure"])

    # SES04: Session expiry uses the configured inactivity period.

    def test_session_has_thirty_minute_expiry(self):
        self.client.force_login(self.user)

        session = self.client.session

        self.assertEqual(
            session.get_expiry_age(),
            1800,
        )

        response = self.client.get(self.application_url)

        session_cookie = response.cookies[
            settings.SESSION_COOKIE_NAME
        ]

        self.assertEqual(
            int(session_cookie["max-age"]),
            1800,
        )

        self.assertTrue(
            settings.SESSION_SAVE_EVERY_REQUEST,
        )

    # SES05: Login rotates the session key to prevent fixation.

    def test_login_rotates_existing_session_key(self):
        session = self.client.session

        session["pre_login_marker"] = "preserved"
        session.save()

        previous_session_key = session.session_key

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": "TestPassword123!",
            },
        )

        self.assertEqual(response.status_code, 302)

        current_session = self.client.session

        self.assertNotEqual(
            current_session.session_key,
            previous_session_key,
        )

        self.assertEqual(
            current_session["pre_login_marker"],
            "preserved",
        )

        self.assertTrue(
            Session.objects.filter(
                session_key=current_session.session_key,
            ).exists()
        )
