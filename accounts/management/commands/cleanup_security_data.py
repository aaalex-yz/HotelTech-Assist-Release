from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import (
    AccountSecurityEvent,
    LoginRateLimitState,
)
from accounts.security import (
    LOGIN_ATTEMPT_RETENTION,
    RATE_LIMIT_STATE_RETENTION,
    SECURITY_EVENT_RETENTION,
)


class Command(BaseCommand):
    help = (
        "Remove expired login request events, old security audit "
        "events and inactive per-IP rate-limit state."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview cleanup counts without deleting records.",
        )

    def handle(self, *args, **options):
        now = timezone.now()
        dry_run = options["dry_run"]

        login_attempt_cutoff = now - LOGIN_ATTEMPT_RETENTION
        security_event_cutoff = now - SECURITY_EVENT_RETENTION
        rate_limit_state_cutoff = now - RATE_LIMIT_STATE_RETENTION

        expired_login_attempts = (
            AccountSecurityEvent.objects.filter(
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_ATTEMPT
                ),
                created_at__lt=login_attempt_cutoff,
            )
        )

        expired_security_events = (
            AccountSecurityEvent.objects
            .exclude(
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_ATTEMPT
                )
            )
            .filter(
                created_at__lt=security_event_cutoff,
            )
        )

        inactive_rate_limit_states = (
            LoginRateLimitState.objects.filter(
                updated_at__lt=rate_limit_state_cutoff,
            )
        )

        attempt_count = expired_login_attempts.count()
        event_count = expired_security_events.count()
        state_count = inactive_rate_limit_states.count()

        self.stdout.write(
            self.style.NOTICE(
                "Security data cleanup preview"
                if dry_run
                else "Security data cleanup"
            )
        )

        self.stdout.write(
            f"Expired login request events: {attempt_count}"
        )

        self.stdout.write(
            f"Expired security audit events: {event_count}"
        )

        self.stdout.write(
            f"Inactive rate-limit states: {state_count}"
        )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "Dry run completed. No records were deleted."
                )
            )
            return

        with transaction.atomic():

            deleted_attempts, _ = expired_login_attempts.delete()
            deleted_events, _ = expired_security_events.delete()
            deleted_states, _ = inactive_rate_limit_states.delete()

        self.stdout.write(
            self.style.SUCCESS(
                "Cleanup completed successfully."
            )
        )

        self.stdout.write(
            f"Login request events deleted: {deleted_attempts}"
        )

        self.stdout.write(
            f"Security audit events deleted: {deleted_events}"
        )

        self.stdout.write(
            f"Inactive rate-limit states deleted: {deleted_states}"
        )
