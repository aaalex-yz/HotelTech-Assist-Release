from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import (
    AccountSecurityEvent,
    LoginRateLimitState,
)


class SecurityDataCleanupTests(TestCase):

    def create_event(self, event_type, username, created_at=None):
        event = AccountSecurityEvent.objects.create(
            event_type=event_type,
            username_attempted=username,
            details="Security maintenance test.",
        )

        if created_at:
            AccountSecurityEvent.objects.filter(
                pk=event.pk,
            ).update(
                created_at=created_at,
            )

        return event

    # MAINT01: Expired login request events are removed.

    def test_cleanup_removes_old_login_attempt_events(self):
        old_event = self.create_event(
            AccountSecurityEvent.EventType.LOGIN_ATTEMPT,
            "old_login",
            timezone.now() - timedelta(hours=25),
        )

        recent_event = self.create_event(
            AccountSecurityEvent.EventType.LOGIN_ATTEMPT,
            "recent_login",
        )

        call_command(
            "cleanup_security_data",
            stdout=StringIO(),
        )

        self.assertFalse(
            AccountSecurityEvent.objects.filter(
                pk=old_event.pk,
            ).exists()
        )

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                pk=recent_event.pk,
            ).exists()
        )

    # MAINT02: Old audit records are removed after retention expires.

    def test_cleanup_removes_expired_security_audit_events(self):
        old_event = self.create_event(
            AccountSecurityEvent.EventType.LOGIN_FAILED,
            "old_security_event",
            timezone.now() - timedelta(days=91),
        )

        recent_event = self.create_event(
            AccountSecurityEvent.EventType.ACCOUNT_LOCKED,
            "recent_security_event",
        )

        call_command(
            "cleanup_security_data",
            stdout=StringIO(),
        )

        self.assertFalse(
            AccountSecurityEvent.objects.filter(
                pk=old_event.pk,
            ).exists()
        )

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                pk=recent_event.pk,
            ).exists()
        )

    # MAINT03: Inactive rate-limit states are removed.

    def test_cleanup_removes_inactive_rate_limit_states(self):
        old_state = LoginRateLimitState.objects.create(
            ip_address="192.0.2.101",
        )

        recent_state = LoginRateLimitState.objects.create(
            ip_address="192.0.2.102",
        )

        LoginRateLimitState.objects.filter(
            pk=old_state.pk,
        ).update(
            updated_at=timezone.now() - timedelta(days=31),
        )

        call_command(
            "cleanup_security_data",
            stdout=StringIO(),
        )

        self.assertFalse(
            LoginRateLimitState.objects.filter(
                pk=old_state.pk,
            ).exists()
        )

        self.assertTrue(
            LoginRateLimitState.objects.filter(
                pk=recent_state.pk,
            ).exists()
        )

    # MAINT04: Dry run previews records without deleting them.

    def test_cleanup_dry_run_does_not_delete_records(self):
        old_event = self.create_event(
            AccountSecurityEvent.EventType.LOGIN_ATTEMPT,
            "dry_run_test",
            timezone.now() - timedelta(hours=25),
        )

        output = StringIO()

        call_command(
            "cleanup_security_data",
            "--dry-run",
            stdout=output,
        )

        self.assertTrue(
            AccountSecurityEvent.objects.filter(
                pk=old_event.pk,
            ).exists()
        )

        self.assertIn(
            "Dry run completed",
            output.getvalue(),
        )
