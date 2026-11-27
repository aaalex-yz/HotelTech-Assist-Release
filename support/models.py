from django.conf import settings
from django.db import models
from django.utils import timezone

from inventory.models import Asset, Location


class SupportRequest(models.Model):
    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        ON_HOLD = "ON_HOLD", "On hold"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_requests",
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="assigned_requests",
    )

    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="support_requests",
    )

    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name="support_requests",
    )

    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )

    description = models.TextField()

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        null=True,
    )

    def __str__(self):
        return f"Request #{self.pk} - {self.get_status_display()}"


class RequestActivity(models.Model):
    request = models.ForeignKey(
        SupportRequest,
        on_delete=models.PROTECT,
        related_name="activities",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="request_activities",
    )

    activity_type = models.CharField(max_length=50)

    details = models.TextField()

    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at"]
        verbose_name_plural = "Request activities"

    def __str__(self):
        return f"Activity #{self.pk} - Request #{self.request_id}"