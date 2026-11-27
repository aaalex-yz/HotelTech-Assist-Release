from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    role_name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.role_name


class Department(models.Model):
    department_name = models.CharField(max_length=100, unique=True)
    contact_email = models.EmailField(unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.department_name


class User(AbstractUser):

    REQUIRED_FIELDS = ["email", "work_email"]

    work_email = models.EmailField(unique=True)

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )

    # Account security and login lockout.
    failed_login_attempts = models.PositiveSmallIntegerField(
        default=0,
    )

    is_locked = models.BooleanField(
        default=False,
    )

    locked_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.username


class AccountSecurityEvent(models.Model):

    class EventType(models.TextChoices):
        LOGIN_ATTEMPT = (
            "LOGIN_ATTEMPT",
            "Login request",
        )

        LOGIN_FAILED = (
            "LOGIN_FAILED",
            "Failed login",
        )

        LOGIN_BLOCKED = (
            "LOGIN_BLOCKED",
            "Blocked login attempt",
        )

        LOGIN_THROTTLED = (
            "LOGIN_THROTTLED",
            "Login request throttled",
        )

        LOGIN_SUCCEEDED = (
            "LOGIN_SUCCEEDED",
            "Successful login",
        )

        ACCOUNT_LOCKED = (
            "ACCOUNT_LOCKED",
            "Account locked",
        )

        ACCOUNT_UNLOCKED = (
            "ACCOUNT_UNLOCKED",
            "Account unlocked",
        )

    account = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="security_events",
    )

    actor = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="security_actions",
    )

    event_type = models.CharField(
        max_length=30,
        choices=EventType.choices,
    )

    username_attempted = models.CharField(
        max_length=150,
        blank=True,
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
    )

    user_agent = models.CharField(
        max_length=512,
        blank=True,
    )

    details = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at", "-id"]

        indexes = [
            models.Index(
                fields=["event_type", "created_at"],
                name="acct_sec_evt_type_dt_idx",
            ),
            models.Index(
                fields=["ip_address", "created_at"],
                name="acct_sec_evt_ip_dt_idx",
            ),
            models.Index(
                fields=["account", "event_type", "created_at"],
                name="acct_sec_acc_evt_dt_idx",
            ),
        ]

        verbose_name = "Account Security Event"
        verbose_name_plural = "Account Security Events"

    def __str__(self):
        account_name = (
            self.account.username
            if self.account_id
            else self.username_attempted or "Unknown account"
        )

        return (
            f"{self.get_event_type_display()} - "
            f"{account_name}"
        )


class LoginRateLimitState(models.Model):
    """
    Persistent per-IP state used to serialize rate-limit checks.

    The actual rolling request count is calculated from
    AccountSecurityEvent records.
    """

    ip_address = models.GenericIPAddressField(
        unique=True,
    )

    last_throttled_event_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Login Rate Limit State"
        verbose_name_plural = "Login Rate Limit States"

    def __str__(self):
        return f"Rate limit state for {self.ip_address}"
