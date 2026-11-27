from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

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

    # DT02: Staff and Technicians cannot access the management dashboard.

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

    # DT03: Anonymous users must authenticate before accessing the management dashboard.

    def test_anonymous_users_are_redirected_to_login(self):

        response = self.client.get(
            reverse("support:management_dashboard")
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            "/accounts/login/",
            response.url,
        )

    # DT04: Repeated incident reporting identifies assets with multiple incidents and counts active statuses correctly.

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

    # DT05: Repeated asset incident results are paginated without losing access to additional matching assets.

    def test_repeated_asset_incidents_are_paginated(self):

        # Create eleven assets with two incidents each.
        for index in range(1, 12):
            asset = Asset.objects.create(
                asset_tag=f"DASH-PAGE-{index:02d}",
                category=self.category,
                location=self.front_desk,
                asset_status=Asset.AssetStatus.ACTIVE,
            )

            for incident_number in range(1, 3):
                self.create_request(
                    description=(
                        f"Pagination test asset {index}, "
                        f"incident {incident_number}."
                    ),
                    reporter=self.staff,
                    assigned_to=self.technician,
                    asset=asset,
                    location=self.front_desk,
                    priority=SupportRequest.Priority.MEDIUM,
                    status=(
                        SupportRequest.Status.OPEN
                        if incident_number == 1
                        else SupportRequest.Status.RESOLVED
                    ),
                )

        self.client.force_login(self.manager)

        dashboard_url = reverse(
            "support:management_dashboard"
        )

        # First page should contain ten of eleven assets.
        first_response = self.client.get(dashboard_url)

        self.assertEqual(first_response.status_code, 200)

        first_page = first_response.context[
            "repeated_asset_incidents"
        ]

        self.assertEqual(first_page.paginator.count, 11)
        self.assertEqual(len(first_page), 10)
        self.assertEqual(first_page.number, 1)
        self.assertTrue(first_page.has_next())

        self.assertContains(
            first_response,
            "incidents_page=2#repeated-incidents",
        )

        # Second page should contain the remaining asset.
        second_response = self.client.get(
            dashboard_url,
            {"incidents_page": "2"},
        )

        self.assertEqual(second_response.status_code, 200)

        second_page = second_response.context[
            "repeated_asset_incidents"
        ]

        self.assertEqual(len(second_page), 1)
        self.assertEqual(second_page.number, 2)
        self.assertTrue(second_page.has_previous())
        self.assertFalse(second_page.has_next())

        self.assertEqual(
            second_page[0]["asset__asset_tag"],
            "DASH-PAGE-11",
        )

        self.assertContains(
            second_response,
            "incidents_page=1#repeated-incidents",
        )

    # DT06: Dashboard tables support independent sorting.

    def test_dashboard_tables_can_be_sorted_independently(self):

        # Two incidents on the first asset.
        low_request = self.create_request(
            description="Dashboard sort: low priority.",
            reporter=self.staff,
            assigned_to=self.technician,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.LOW,
            status=SupportRequest.Status.OPEN,
        )

        self.create_request(
            description="Dashboard sort: medium priority.",
            reporter=self.staff,
            assigned_to=self.technician,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.RESOLVED,
        )

        # Three incidents on the second asset.
        critical_request = self.create_request(
            description="Dashboard sort: critical priority.",
            reporter=self.staff,
            assigned_to=self.other_technician,
            asset=self.maintenance_asset,
            location=self.reception,
            priority=SupportRequest.Priority.CRITICAL,
            status=SupportRequest.Status.OPEN,
        )

        self.create_request(
            description="Dashboard sort: second asset incident 2.",
            reporter=self.staff,
            assigned_to=self.technician,
            asset=self.maintenance_asset,
            location=self.reception,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.IN_PROGRESS,
        )

        self.create_request(
            description="Dashboard sort: second asset incident 3.",
            reporter=self.staff,
            assigned_to=self.technician,
            asset=self.maintenance_asset,
            location=self.reception,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.RESOLVED,
        )

        # Create activity records for independent activity sorting.
        RequestActivity.objects.create(
            request=low_request,
            user=self.staff,
            activity_type="NOTE",
            details="Dashboard sorting test note.",
        )

        RequestActivity.objects.create(
            request=critical_request,
            user=self.technician,
            activity_type="CREATED",
            details="Dashboard sorting test creation.",
        )

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("support:management_dashboard"),
            {
                "ri_sort": "total",
                "ri_direction": "asc",
                "rr_sort": "priority",
                "rr_direction": "asc",
                "ra_sort": "activity",
                "ra_direction": "asc",
            },
        )

        self.assertEqual(response.status_code, 200)

        # Repeated incidents: two incidents before three.
        repeated_rows = list(
            response.context["repeated_asset_incidents"]
        )

        self.assertEqual(len(repeated_rows), 2)

        self.assertEqual(
            [row["incident_count"] for row in repeated_rows],
            [2, 3],
        )

        self.assertEqual(
            response.context["repeated_sorting"]["sort_by"],
            "total",
        )

        # Recent requests: Low, Medium, Critical.
        recent_requests = list(
            response.context["recent_requests"]
        )

        priorities = [
            item.priority for item in recent_requests
        ]

        self.assertEqual(
            priorities,
            [
                SupportRequest.Priority.LOW,
                SupportRequest.Priority.MEDIUM,
                SupportRequest.Priority.MEDIUM,
                SupportRequest.Priority.MEDIUM,
                SupportRequest.Priority.CRITICAL,
            ],
        )

        self.assertEqual(
            response.context["recent_request_sorting"]["sort_by"],
            "priority",
        )

        # Recent activity: alphabetical activity type.
        recent_activities = list(
            response.context["recent_activity"]
        )

        self.assertEqual(
            [item.activity_type for item in recent_activities],
            ["CREATED", "NOTE"],
        )

        self.assertEqual(
            response.context["recent_activity_sorting"]["sort_by"],
            "activity",
        )

    # DT07: Recent Support Requests displays and sorts reporters correctly.

    def test_dashboard_recent_requests_display_and_sort_reporters(self):

        self.create_request(
            description="Reporter test: manager submission.",
            reporter=self.manager,
            assigned_to=None,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.OPEN,
        )

        self.create_request(
            description="Reporter test: administrator submission.",
            reporter=self.admin,
            assigned_to=None,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.OPEN,
        )

        self.create_request(
            description="Reporter test: staff submission.",
            reporter=self.staff,
            assigned_to=None,
            asset=self.active_asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.OPEN,
        )

        url = reverse("support:management_dashboard")

        # Both roles must see You for their own submission.
        for user, other_user in (
            (self.manager, self.admin),
            (self.admin, self.manager),
        ):
            self.client.force_login(user)

            response = self.client.get(url)

            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Reporter")
            self.assertContains(response, "You")

            self.assertContains(
                response,
                self.staff.username,
            )

            self.assertContains(
                response,
                other_user.username,
            )

            # Ascending reporter order.
            ascending_response = self.client.get(
                url,
                {
                    "rr_sort": "reporter",
                    "rr_direction": "asc",
                },
            )

            self.assertEqual(
                ascending_response.status_code,
                200,
            )

            ascending_reporters = [
                item.reporter.username
                for item in ascending_response.context["recent_requests"]
            ]

            self.assertEqual(
                ascending_reporters,
                [
                    "dashboard_admin",
                    "dashboard_manager",
                    "dashboard_staff",
                ],
            )

            self.assertEqual(
                ascending_response.context[
                    "recent_request_sorting"
                ]["sort_by"],
                "reporter",
            )

            # Descending reporter order.
            descending_response = self.client.get(
                url,
                {
                    "rr_sort": "reporter",
                    "rr_direction": "desc",
                },
            )

            self.assertEqual(
                descending_response.status_code,
                200,
            )

            descending_reporters = [
                item.reporter.username
                for item in descending_response.context["recent_requests"]
            ]

            self.assertEqual(
                descending_reporters,
                [
                    "dashboard_staff",
                    "dashboard_manager",
                    "dashboard_admin",
                ],
            )

    # DT08: Recent Support Requests selects the latest eight submissions and supports chronological sorting.

    def test_dashboard_recent_requests_sort_by_submission_timestamp(self):
        base_timestamp = timezone.now() - timedelta(days=10)

        created_requests = []

        for index in range(10):
            support_request = self.create_request(
                description=f"Dashboard timestamp fixture {index:02d}.",
                reporter=self.staff,
                assigned_to=None,
                asset=self.active_asset,
                location=self.front_desk,
                priority=SupportRequest.Priority.MEDIUM,
                status=SupportRequest.Status.OPEN,
            )

            created_requests.append(support_request)

            if index == 0:
                timestamp = None
            else:
                timestamp = base_timestamp + timedelta(
                    days=index
                )

            SupportRequest.objects.filter(
                pk=support_request.pk
            ).update(created_at=timestamp)

        self.client.force_login(self.manager)

        url = reverse("support:management_dashboard")

        # Default ordering selects the eight latest dated requests.
        default_response = self.client.get(url)

        self.assertEqual(default_response.status_code, 200)

        default_requests = list(
            default_response.context["recent_requests"]
        )

        self.assertEqual(len(default_requests), 8)

        self.assertEqual(
            [item.pk for item in default_requests],
            [
                created_requests[index].pk
                for index in range(9, 1, -1)
            ],
        )

        # The two oldest records, including the undated record,
        # must not displace more recent dated submissions.
        default_ids = {
            item.pk for item in default_requests
        }

        self.assertNotIn(created_requests[0].pk, default_ids)
        self.assertNotIn(created_requests[1].pk, default_ids)

        # Ascending chronological sorting within the selected eight.
        ascending_response = self.client.get(
            url,
            {
                "rr_sort": "request",
                "rr_direction": "asc",
            },
        )

        self.assertEqual(ascending_response.status_code, 200)

        ascending_requests = list(
            ascending_response.context["recent_requests"]
        )

        self.assertEqual(
            [item.pk for item in ascending_requests],
            [
                created_requests[index].pk
                for index in range(2, 10)
            ],
        )

        self.assertEqual(
            ascending_response.context[
                "recent_request_sorting"
            ]["sort_by"],
            "request",
        )

        # Descending chronological sorting.
        descending_response = self.client.get(
            url,
            {
                "rr_sort": "request",
                "rr_direction": "desc",
            },
        )

        self.assertEqual(descending_response.status_code, 200)

        descending_requests = list(
            descending_response.context["recent_requests"]
        )

        self.assertEqual(
            [item.pk for item in descending_requests],
            [
                created_requests[index].pk
                for index in range(9, 1, -1)
            ],
        )

        expected_timestamp = timezone.localtime(
            base_timestamp + timedelta(days=9)
        ).strftime("%d %b %Y, %H:%M")

        self.assertContains(
            descending_response,
            expected_timestamp,
        )
