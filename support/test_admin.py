from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from inventory.models import Asset, AssetCategory, Location

from .models import RequestActivity, SupportRequest


class SupportAdminReadOnlyTests(TestCase):
    """Verify that support administration is read-only."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_test",
            work_email="admin@test.com.au",
            password="TestPassword123!",
        )
        self.client.force_login(self.admin)

        self.location = Location.objects.create(
            location_code="ADMIN-TEST",
        )
        self.category = AssetCategory.objects.create(
            category_name="Admin Test Equipment",
        )
        self.asset = Asset.objects.create(
            asset_tag="ADMIN-TEST-001",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )
        self.support_request = SupportRequest.objects.create(
            reporter=self.admin,
            assigned_to=None,
            asset=self.asset,
            location=self.location,
            priority=SupportRequest.Priority.HIGH,
            status=SupportRequest.Status.OPEN,
            description="Admin read-only test request.",
        )
        self.activity = RequestActivity.objects.create(
            request=self.support_request,
            user=self.admin,
            activity_type="NOTE",
            details="Admin read-only test activity.",
        )

    # TA01: Superuser can view the Support Request admin list.

    def test_support_request_admin_list_is_viewable(self):
        response = self.client.get(
            reverse("admin:support_supportrequest_changelist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            self.support_request,
            response.context["cl"].result_list,
        )

    # TA02: Support Requests cannot be added through Django admin.

    def test_support_request_admin_add_is_denied(self):
        response = self.client.get(
            reverse("admin:support_supportrequest_add")
        )

        self.assertEqual(response.status_code, 403)

    # TA03: Support Requests cannot be changed through Django admin.

    def test_support_request_admin_change_is_denied(self):
        original_description = self.support_request.description

        response = self.client.post(
            reverse(
                "admin:support_supportrequest_change",
                args=[self.support_request.pk],
            ),
            {
                "description": "Unauthorised admin modification.",
            },
        )

        self.assertEqual(response.status_code, 403)

        self.support_request.refresh_from_db()
        self.assertEqual(
            self.support_request.description,
            original_description,
        )

    # TA04: Support Requests cannot be deleted through Django admin.

    def test_support_request_admin_delete_is_denied(self):
        response = self.client.post(
            reverse(
                "admin:support_supportrequest_delete",
                args=[self.support_request.pk],
            ),
            {"post": "yes"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            SupportRequest.objects.filter(
                pk=self.support_request.pk
            ).exists()
        )

    # TA05: Activity history is visible but read-only in the admin.

    def test_activity_admin_list_is_viewable(self):
        response = self.client.get(
            reverse("admin:support_requestactivity_changelist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            self.activity,
            response.context["cl"].result_list,
        )

    # TA06: Activity records cannot be added through Django admin.

    def test_activity_admin_add_is_denied(self):
        response = self.client.get(
            reverse("admin:support_requestactivity_add")
        )

        self.assertEqual(response.status_code, 403)

    # TA07: Activity records cannot be changed through Django admin.

    def test_activity_admin_change_is_denied(self):
        original_details = self.activity.details

        response = self.client.post(
            reverse(
                "admin:support_requestactivity_change",
                args=[self.activity.pk],
            ),
            {
                "details": "Unauthorised activity modification.",
            },
        )

        self.assertEqual(response.status_code, 403)

        self.activity.refresh_from_db()
        self.assertEqual(self.activity.details, original_details)

    # TA08: Activity records cannot be deleted through Django admin.

    def test_activity_admin_delete_is_denied(self):
        response = self.client.post(
            reverse(
                "admin:support_requestactivity_delete",
                args=[self.activity.pk],
            ),
            {"post": "yes"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            RequestActivity.objects.filter(
                pk=self.activity.pk
            ).exists()
        )
