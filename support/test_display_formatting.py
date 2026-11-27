import json
import re
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import AccountSecurityEvent, Role
from inventory.models import Asset, AssetCategory, Location
from support.models import RequestActivity, SupportRequest

User = get_user_model()


class DisplayAndFormFilteringTests(TestCase):
    def setUp(self):
        self.staff_role, _ = Role.objects.get_or_create(role_name="Staff")
        self.manager_role, _ = Role.objects.get_or_create(role_name="Manager")

        self.staff_user = User.objects.create_user(
            username="qa_staff_display",
            work_email="qa_staff_display@hoteltechassist.com.au",
            password="StrongPassword123!",
            role=self.staff_role,
        )
        self.manager_user = User.objects.create_user(
            username="qa_manager_display",
            work_email="qa_manager_display@hoteltechassist.com.au",
            password="StrongPassword123!",
            role=self.manager_role,
        )

        self.front_desk = Location.objects.create(location_code="QA-FRONT-DESK")
        self.office = Location.objects.create(location_code="QA-OFFICE")
        self.category = AssetCategory.objects.create(category_name="QA Laptops")

        self.front_asset = Asset.objects.create(
            asset_tag="QA-LAP-001",
            category=self.category,
            location=self.front_desk,
            asset_status=Asset.AssetStatus.ACTIVE,
        )
        self.office_asset = Asset.objects.create(
            asset_tag="QA-LAP-002",
            category=self.category,
            location=self.office,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

    # DISP01: Create request view embeds active assets grouped by location ID
    def test_create_request_embeds_assets_grouped_by_location(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("support:create_request"))
        self.assertEqual(response.status_code, 200)

        match = re.search(
            r'<script id="assets-by-location-data" type="application/json">(.*?)</script>',
            response.content.decode(),
        )
        self.assertIsNotNone(match)

        grouped = json.loads(match.group(1))
        self.assertEqual(
            grouped.get(str(self.front_desk.pk)),
            [{"id": str(self.front_asset.pk), "label": "QA-LAP-001"}],
        )
        self.assertEqual(
            grouped.get(str(self.office.pk)),
            [{"id": str(self.office_asset.pk), "label": "QA-LAP-002"}],
        )

    # DISP02: Request detail view renders all timeline activities as formatted HTML bullets
    def test_request_detail_renders_all_activities_as_formatted_bullets(self):
        support_request = SupportRequest.objects.create(
            reporter=self.staff_user,
            location=self.front_desk,
            asset=self.front_asset,
            description="Display formatting check",
        )
        RequestActivity.objects.create(
            request=support_request,
            user=self.staff_user,
            activity_type="CREATED",
            details="Support request submitted.",
        )
        RequestActivity.objects.create(
            request=support_request,
            user=self.manager_user,
            activity_type="PRIORITY_UPDATED",
            details="Priority changed from Medium to Critical. Reason: Immediate impact.",
        )

        self.client.force_login(self.staff_user)
        response = self.client.get(
            reverse("support:request_detail", args=[support_request.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "<ul><li>Support request submitted.</li></ul>",
            html=True,
        )
        self.assertContains(
            response,
            "<ul>"
            "<li>Priority changed from <em>Medium</em> to <em>Critical</em>.</li>"
            "<li><em>Reason:</em> Immediate impact.</li>"
            "</ul>",
            html=True,
        )

    # DISP03: Management dashboard formats recent activity entries with structured markup
    def test_management_dashboard_formats_recent_activity_details(self):
        support_request = SupportRequest.objects.create(
            reporter=self.staff_user,
            location=self.front_desk,
            asset=self.front_asset,
            description="Dashboard formatting check",
        )
        RequestActivity.objects.create(
            request=support_request,
            user=self.manager_user,
            activity_type="PRIORITY_UPDATED",
            details="Priority changed from Low to High. Reason: Front desk outage.",
        )

        self.client.force_login(self.manager_user)
        response = self.client.get(reverse("support:management_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "<div>Priority changed from <em>Low</em> to <em>High</em>.</div>"
            "<div><em>Reason:</em> Front desk outage.</div>",
            html=True,
        )

    # DISP04: Security dashboard formats account unlock reason details cleanly
    def test_security_dashboard_formats_unlock_reason_details(self):
        AccountSecurityEvent.objects.create(
            event_type=AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED,
            account=self.staff_user,
            actor=self.manager_user,
            username_attempted=self.staff_user.username,
            details="Reason: Identity verified at front desk.",
        )

        self.client.force_login(self.manager_user)
        response = self.client.get(reverse("security_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "<em>Reason:</em> Identity verified at front desk.",
            html=True,
        )

    # DISP05: Backend rejects inactive assets submitted directly
    def test_create_request_rejects_inactive_asset_submitted_directly(self):
        inactive_asset = Asset.objects.create(
            asset_tag="QA-LAP-INACTIVE",
            category=self.category,
            location=self.front_desk,
            asset_status=Asset.AssetStatus.INACTIVE,
        )

        self.client.force_login(self.staff_user)

        response = self.client.post(
            reverse("support:create_request"),
            {
                "location": self.front_desk.pk,
                "asset": inactive_asset.pk,
                "priority": "HIGH",
                "description": "Testing direct submission of an inactive asset.",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("asset", response.context["form"].errors)

        self.assertFalse(
            SupportRequest.objects.filter(
                reporter=self.staff_user
            ).exists()
        )
