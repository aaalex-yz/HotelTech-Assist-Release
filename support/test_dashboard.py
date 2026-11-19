from django.test import TestCase
from django.urls import reverse

from accounts.models import Role, User
from accounts.permissions import Roles
from inventory.models import Asset, AssetCategory, Location
from support.models import RequestActivity, SupportRequest


class ManagementDashboardTests(TestCase):

    def setUp(self):
        # Organisational roles
        self.staff_role = Role.objects.create(
            role_name=Roles.STAFF
        )
        self.technician_role = Role.objects.create(
            role_name=Roles.TECHNICIAN
        )
        self.manager_role = Role.objects.create(
            role_name=Roles.MANAGER
        )
        self.admin_role = Role.objects.create(
            role_name=Roles.ADMINISTRATOR
        )

        # Test users
        self.staff = self.create_user(
            "dashboard_staff",
            "dashboard.staff@test.com",
            self.staff_role,
        )
        self.technician = self.create_user(
            "dashboard_technician",
            "dashboard.technician@test.com",
            self.technician_role,
        )
        self.other_technician = self.create_user(
            "dashboard_technician2",
            "dashboard.technician2@test.com",
            self.technician_role,
        )
        self.manager = self.create_user(
            "dashboard_manager",
            "dashboard.manager@test.com",
            self.manager_role,
        )
        self.admin = self.create_user(
            "dashboard_admin",
            "dashboard.admin@test.com",
            self.admin_role,
        )

        # Hotel locations
        self.front_desk = Location.objects.create(
            location_code="FRONT-DESK"
        )
        self.reception = Location.objects.create(
            location_code="RECEPTION"
        )

        # Asset category
        self.category = AssetCategory.objects.create(
            category_name="Computers and Laptops"
        )

        # Registered assets
        self.active_asset = Asset.objects.create(
            asset_tag="DASH-LAP-001",
            category=self.category,
            location=self.front_desk,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        self.maintenance_asset = Asset.objects.create(
            asset_tag="DASH-LAP-002",
            category=self.category,
            location=self.reception,
            asset_status=Asset.AssetStatus.UNDER_MAINTENANCE,
        )

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            work_email=email,
            password="TestPassword123!",
            role=role,
        )

    def create_request(
        self,
        description,
        reporter,
        assigned_to,
        asset,
        location,
        priority,
        status,
    ):
        return SupportRequest.objects.create(
            description=description,
            reporter=reporter,
            assigned_to=assigned_to,
            asset=asset,
            location=location,
            priority=priority,
            status=status,
        )

    # DT01: Managers and Administrators can view
    # the dashboard and its aggregated operational data.

    def test_manager_and_admin_can_view_dashboard_and_metrics(self):

        open_request = self.create_request(
            description="Dashboard test: open high-priority request.",
            reporter=self.staff,
            assigned_to=None,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.HIGH,
            status=SupportRequest.Status.OPEN,
        )

        progress_request = self.create_request(
            description="Dashboard test: critical request in progress.",
            reporter=self.staff,
            assigned_to=self.technician,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.CRITICAL,
            status=SupportRequest.Status.IN_PROGRESS,
        )

        resolved_request = self.create_request(
            description="Dashboard test: resolved low-priority request.",
            reporter=self.staff,
            assigned_to=self.other_technician,
            asset=self.maintenance_asset,
            location=self.reception,
            priority=SupportRequest.Priority.LOW,
            status=SupportRequest.Status.RESOLVED,
        )

        # Create activity records for the dashboard feed.
        RequestActivity.objects.create(
            request=open_request,
            user=self.staff,
            activity_type="CREATED",
            details="Dashboard testing: request submitted.",
        )

        RequestActivity.objects.create(
            request=progress_request,
            user=self.technician,
            activity_type="STATUS_UPDATED",
            details="Dashboard testing: investigation started.",
        )

        dashboard_url = reverse(
            "support:management_dashboard"
        )

        for user in (self.manager, self.admin):

            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(dashboard_url)

                self.assertEqual(response.status_code, 200)

                # Dashboard interface
                self.assertContains(
                    response,
                    "Management Dashboard",
                )
                self.assertContains(
                    response,
                    "Requests by Priority",
                )
                self.assertContains(
                    response,
                    "Recent Activity",
                )

                # Operational metrics
                self.assertEqual(
                    response.context["total_requests"],
                    3,
                )
                self.assertEqual(
                    response.context["open_requests"],
                    1,
                )
                self.assertEqual(
                    response.context["in_progress_requests"],
                    1,
                )
                self.assertEqual(
                    response.context["on_hold_requests"],
                    0,
                )
                self.assertEqual(
                    response.context["high_priority_active_requests"],
                    2,
                )
                self.assertEqual(
                    response.context["unassigned_active_requests"],
                    1,
                )

                # Asset metrics
                self.assertEqual(
                    response.context["total_assets"],
                    2,
                )
                self.assertEqual(
                    response.context["active_assets"],
                    1,
                )
                self.assertEqual(
                    response.context["maintenance_assets"],
                    1,
                )

                # Priority distribution
                priority_summary = {
                    item["label"]: item
                    for item in response.context["priority_summary"]
                }

                self.assertEqual(
                    priority_summary["Critical"]["total"],
                    1,
                )
                self.assertEqual(
                    priority_summary["High"]["total"],
                    1,
                )
                self.assertEqual(
                    priority_summary["Low"]["total"],
                    1,
                )
                self.assertEqual(
                    priority_summary["Critical"]["percentage"],
                    33,
                )

                # Request status distribution
                status_summary = {
                    item["label"]: item
                    for item in response.context["status_summary"]
                }

                self.assertEqual(
                    status_summary["Open"]["total"],
                    1,
                )
                self.assertEqual(
                    status_summary["In progress"]["total"],
                    1,
                )
                self.assertEqual(
                    status_summary["Resolved"]["total"],
                    1,
                )

                # Location distribution
                location_summary = list(
                    response.context["location_summary"]
                )

                self.assertEqual(
                    location_summary[0]["location__location_code"],
                    "FRONT-DESK",
                )
                self.assertEqual(
                    location_summary[0]["total"],
                    2,
                )

                # Recent requests and activities
                recent_requests = list(
                    response.context["recent_requests"]
                )

                self.assertEqual(
                    len(recent_requests),
                    3,
                )
                self.assertEqual(
                    recent_requests[0].pk,
                    resolved_request.pk,
                )

                self.assertEqual(
                    response.context["recent_activity"].count(),
                    2,
                )

                self.assertContains(
                    response,
                    "Dashboard testing: request submitted.",
                )

                self.assertContains(
                    response,
                    "Dashboard testing: investigation started.",
                )

    # DT02: Staff and Technicians cannot access
    # the management dashboard.

    def test_staff_and_technicians_are_denied_dashboard_access(self):

        dashboard_url = reverse(
            "support:management_dashboard"
        )

        for user in (self.staff, self.technician):

            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                navigation_response = self.client.get(
                    reverse("support:request_list")
                )

                self.assertEqual(
                    navigation_response.status_code,
                    200,
                )

                self.assertNotContains(
                    navigation_response,
                    "Management Dashboard",
                )

                dashboard_response = self.client.get(
                    dashboard_url
                )

                self.assertEqual(
                    dashboard_response.status_code,
                    403,
                )

    # DT03: Anonymous users must authenticate
    # before accessing the management dashboard.

    def test_anonymous_users_are_redirected_to_login(self):

        response = self.client.get(
            reverse("support:management_dashboard")
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            "/accounts/login/",
            response.url,
        )

    # DT04: Repeated incident reporting identifies assets
    # with multiple incidents and counts active statuses correctly.

    def test_repeated_asset_incidents_are_aggregated_correctly(self):

        # Create five incidents linked to the same asset.
        repeated_statuses = (
            SupportRequest.Status.OPEN,
            SupportRequest.Status.IN_PROGRESS,
            SupportRequest.Status.ON_HOLD,
            SupportRequest.Status.RESOLVED,
            SupportRequest.Status.CLOSED,
        )

        for index, status in enumerate(repeated_statuses, start=1):
            self.create_request(
                description=f"Repeated asset incident {index}.",
                reporter=self.staff,
                assigned_to=self.technician,
                asset=self.active_asset,
                location=self.front_desk,
                priority=SupportRequest.Priority.MEDIUM,
                status=status,
            )

        # Create an isolated incident linked to another asset.
        self.create_request(
            description="Single incident on another asset.",
            reporter=self.staff,
            assigned_to=None,
            asset=self.maintenance_asset,
            location=self.reception,
            priority=SupportRequest.Priority.LOW,
            status=SupportRequest.Status.OPEN,
        )

        # Create an incident without an associated asset.
        self.create_request(
            description="Location-wide network disruption.",
            reporter=self.staff,
            assigned_to=None,
            asset=None,
            location=self.front_desk,
            priority=SupportRequest.Priority.HIGH,
            status=SupportRequest.Status.OPEN,
        )

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("support:management_dashboard")
        )

        self.assertEqual(response.status_code, 200)

        report_rows = list(
            response.context["repeated_asset_incidents"]
        )

        # Only the asset with multiple incidents should appear.
        self.assertEqual(len(report_rows), 1)

        row = report_rows[0]

        self.assertEqual(
            row["asset_id"],
            self.active_asset.pk,
        )

        self.assertEqual(
            row["asset__asset_tag"],
            "DASH-LAP-001",
        )

        self.assertEqual(
            row["asset__category__category_name"],
            "Computers and Laptops",
        )

        # All five incidents count towards historical total.
        self.assertEqual(
            row["incident_count"],
            5,
        )

        # OPEN, IN_PROGRESS and ON_HOLD count as active.
        self.assertEqual(
            row["active_incident_count"],
            3,
        )

        # Dashboard presents the asset link and optional association.
        self.assertContains(
            response,
            "Related Asset",
        )

        self.assertContains(
            response,
            "DASH-LAP-001",
        )

        self.assertContains(
            response,
            "Not linked",
        )
