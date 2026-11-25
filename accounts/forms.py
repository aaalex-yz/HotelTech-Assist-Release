import ipaddress

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (
    AccountSecurityEvent,
    LoginRateLimitState,
)
from .security import (
    FAILED_LOGIN_WINDOW,
    LOGIN_REQUEST_WINDOW,
    MAX_FAILED_LOGIN_ATTEMPTS,
    MAX_LOGIN_REQUESTS_PER_IP,
    THROTTLE_AUDIT_INTERVAL,
)


class SecureAuthenticationForm(AuthenticationForm):

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": (
            "Unable to sign in. Please check your credentials. "
            "If you continue to have trouble accessing your account, "
            "contact your Manager or Administrator."
        ),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs[
            "aria-describedby"
        ] = "username-error"
        self.fields["password"].widget.attrs[
            "aria-describedby"
        ] = "password-error"

    def clean(self):

        username = self.cleaned_data.get("username", "")
        password = self.cleaned_data.get("password", "")

        # Apply source-IP throttling to every submitted login form.
        # Incomplete form submissions are also included.
        if not self._register_login_request(username):
            self.user_cache = None
            raise self.get_invalid_login_error()

        if not username or not password:
            return super().clean()

        try:
            cleaned_data = super().clean()

        except ValidationError:
            self._record_failed_login(username)
            raise

        authenticated_user = self.get_user()

        if authenticated_user:
            self._record_successful_login(
                authenticated_user,
                username,
            )

        return cleaned_data

    def _get_request_metadata(self):
        from .client_ip import get_client_ip

        meta = getattr(self.request, "META", {})

        ip_address = get_client_ip(meta)

        user_agent = meta.get(
            "HTTP_USER_AGENT",
            "",
        )[:512]

        return ip_address, user_agent

    def _create_security_event(
        self,
        event_type,
        *,
        account=None,
        username="",
        details="",
    ):
        ip_address, user_agent = self._get_request_metadata()

        return AccountSecurityEvent.objects.create(
            account=account,
            actor=None,
            event_type=event_type,
            username_attempted=username,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
        )

    def _register_login_request(self, username):
        """
        Enforce a rolling per-IP login request limit.

        The database row for each IP serializes simultaneous
        requests so concurrent submissions cannot all pass
        an outdated request count.
        """

        now = timezone.now()
        ip_address, _ = self._get_request_metadata()

        # If no valid source address is available, retain login
        # functionality and record the request without IP throttling.
        if ip_address is None:
            self._create_security_event(
                AccountSecurityEvent.EventType.LOGIN_ATTEMPT,
                username=username,
                details=(
                    "Login request received without a valid source IP."
                ),
            )
            return True

        with transaction.atomic():

            state, _ = LoginRateLimitState.objects.get_or_create(
                ip_address=ip_address,
            )

            state = (
                LoginRateLimitState.objects
                .select_for_update()
                .get(pk=state.pk)
            )

            window_start = now - LOGIN_REQUEST_WINDOW

            recent_requests = AccountSecurityEvent.objects.filter(
                ip_address=ip_address,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_ATTEMPT
                ),
                created_at__gte=window_start,
            ).count()

            if recent_requests >= MAX_LOGIN_REQUESTS_PER_IP:

                should_log_throttle = (
                    state.last_throttled_event_at is None
                    or state.last_throttled_event_at
                    <= now - THROTTLE_AUDIT_INTERVAL
                )

                if should_log_throttle:
                    self._create_security_event(
                        AccountSecurityEvent.EventType.LOGIN_THROTTLED,
                        username=username,
                        details=(
                            "Login request rejected because the source "
                            f"IP exceeded {MAX_LOGIN_REQUESTS_PER_IP} "
                            "requests within the rolling "
                            f"{int(LOGIN_REQUEST_WINDOW.total_seconds() / 60)}-minute window."
                        ),
                    )

                    state.last_throttled_event_at = now

                    state.save(
                        update_fields=[
                            "last_throttled_event_at",
                            "updated_at",
                        ]
                    )
                else:
                    state.save(
                        update_fields=["updated_at"],
                    )

                return False

            self._create_security_event(
                AccountSecurityEvent.EventType.LOGIN_ATTEMPT,
                username=username,
                details="Login request received.",
            )

            # Refresh activity even if the IP has been active for months.
            state.save(
                update_fields=["updated_at"],
            )

            return True

    def _record_failed_login(self, username):
        User = get_user_model()
        username_field = User.USERNAME_FIELD
        now = timezone.now()

        with transaction.atomic():

            account = (
                User.objects
                .select_for_update()
                .filter(**{username_field: username})
                .first()
            )

            # Unknown usernames are recorded without creating accounts.
            if account is None:
                self._create_security_event(
                    AccountSecurityEvent.EventType.LOGIN_FAILED,
                    username=username,
                    details="Login attempted with invalid credentials.",
                )
                return

            # Already locked accounts cannot accumulate further failures.
            if account.is_locked:
                self._create_security_event(
                    AccountSecurityEvent.EventType.LOGIN_BLOCKED,
                    account=account,
                    username=username,
                    details=(
                        "Login rejected because the account is locked."
                    ),
                )
                return

            self._create_security_event(
                AccountSecurityEvent.EventType.LOGIN_FAILED,
                account=account,
                username=username,
                details="Invalid login credentials.",
            )

            # Inactive accounts do not accumulate lockout counters.
            if not account.is_active:
                return

            # Establish the beginning of the rolling failure window.
            window_start = now - FAILED_LOGIN_WINDOW

            last_successful_login = (
                AccountSecurityEvent.objects
                .filter(
                    account=account,
                    event_type=(
                        AccountSecurityEvent.EventType.LOGIN_SUCCEEDED
                    ),
                )
                .order_by("-created_at", "-id")
                .first()
            )

            # Failures before the last successful login are excluded.
            if (
                last_successful_login
                and last_successful_login.created_at > window_start
            ):
                window_start = last_successful_login.created_at

            recent_failures = AccountSecurityEvent.objects.filter(
                account=account,
                event_type=(
                    AccountSecurityEvent.EventType.LOGIN_FAILED
                ),
                created_at__gte=window_start,
            ).count()

            account.failed_login_attempts = recent_failures

            if recent_failures >= MAX_FAILED_LOGIN_ATTEMPTS:

                account.is_locked = True
                account.locked_at = timezone.now()

                account.save(
                    update_fields=[
                        "failed_login_attempts",
                        "is_locked",
                        "locked_at",
                    ]
                )

                self._create_security_event(
                    AccountSecurityEvent.EventType.ACCOUNT_LOCKED,
                    account=account,
                    username=username,
                    details=(
                        "Account automatically locked after "
                        f"{MAX_FAILED_LOGIN_ATTEMPTS} failed login "
                        "attempts within the rolling "
                        f"{int(FAILED_LOGIN_WINDOW.total_seconds() / 60)}-minute window."
                    ),
                )

            else:
                account.save(
                    update_fields=[
                        "failed_login_attempts",
                    ]
                )

    def _record_successful_login(self, account, username):
        User = get_user_model()
        account_locked = False

        with transaction.atomic():

            current_account = (
                User.objects
                .select_for_update()
                .get(pk=account.pk)
            )

            # Recheck the lockout state while holding the account lock.
            if current_account.is_locked:

                self._create_security_event(
                    AccountSecurityEvent.EventType.LOGIN_BLOCKED,
                    account=current_account,
                    username=username,
                    details=(
                        "Correct credentials supplied, but login "
                        "was rejected because the account is locked."
                    ),
                )

                account_locked = True

            else:

                if current_account.failed_login_attempts:
                    current_account.failed_login_attempts = 0

                    current_account.save(
                        update_fields=[
                            "failed_login_attempts",
                        ]
                    )

                self._create_security_event(
                    AccountSecurityEvent.EventType.LOGIN_SUCCEEDED,
                    account=current_account,
                    username=username,
                    details="User authenticated successfully.",
                )

        if account_locked:
            self.user_cache = None
            raise self.get_invalid_login_error()