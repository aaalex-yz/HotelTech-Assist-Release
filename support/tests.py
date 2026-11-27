from datetime import timedelta
from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from accounts.permissions import Roles
from inventory.models import Asset, AssetCategory, Location

from .models import RequestActivity, SupportRequest
from .views import permitted_status_transitions


class SupportWorkflowTests(TestCase):

    def setUp(self):
        # Roles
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
            "staff",
            "staff@hoteltechassist.com.au",
            self.staff_role,
        )
        self.technician = self.create_user(
            "technician",
            "technician@hoteltechassist.com.au",
            self.technician_role,
        )
        self.other_technician = self.create_user(
            "technician2",
            "technician2@hoteltechassist.com.au",
            self.technician_role,
        )
        self.manager = self.create_user(
            "manager",
            "manager@hoteltechassist.com.au",
            self.manager_role,
        )
        self.admin = self.create_user(
            "admin",
            "admin@hoteltechassist.com.au",
            self.admin_role,
        )

        # Locations and assets
        self.front_desk = Location.objects.create(
            location_code="FRONT-DESK"
        )
        self.reception = Location.objects.create(
            location_code="RECEPTION"
        )

        self.category = AssetCategory.objects.create(
            category_name="Computers and Laptops"
        )

        self.asset = Asset.objects.create(
            asset_tag="TEST-LAP-001",
            category=self.category,
            location=self.front_desk,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        self.other_asset = Asset.objects.create(
            asset_tag="TEST-LAP-002",
            category=self.category,
            location=self.reception,
            asset_status=Asset.AssetStatus.ACTIVE,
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
        reporter=None,
        assigned_to=None,
        status=SupportRequest.Status.OPEN,
    ):
        return SupportRequest.objects.create(
            reporter=reporter or self.staff,
            assigned_to=assigned_to,
            asset=self.asset,
            location=self.front_desk,
            priority=SupportRequest.Priority.HIGH,
            status=status,
            description="Test support request.",
        )

    # TC01: Staff submits a support request

    def test_staff_can_submit_request(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("support:create_request"),
            {
                "location": self.front_desk.pk,
                "asset": self.asset.pk,
                "priority": "HIGH",
                "description": "Workstation network failure.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request = SupportRequest.objects.get(
            reporter=self.staff
        )

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.OPEN,
        )

        self.assertIsNone(support_request.assigned_to)

        self.assertTrue(
            support_request.activities.filter(
                activity_type="CREATED"
            ).exists()
        )

    # TC02: Authenticated users without an organisational role cannot submit requests.

    def test_roleless_user_cannot_submit_request(self):
        roleless_user = User.objects.create_user(
            username="roleless",
            work_email="roleless@hoteltechassist.com.au",
            password="TestPassword123!",
            role=None,
        )

        self.client.force_login(roleless_user)

        response = self.client.post(
            reverse("support:create_request"),
            {
                "location": self.front_desk.pk,
                "asset": self.asset.pk,
                "priority": "HIGH",
                "description": "Unauthorised support request.",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(SupportRequest.objects.count(), 0)
        self.assertEqual(RequestActivity.objects.count(), 0)

    # TC03: Asset and location consistency

    def test_mismatched_asset_location_is_rejected(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("support:create_request"),
            {
                "location": self.front_desk.pk,
                "asset": self.other_asset.pk,
                "priority": "HIGH",
                "description": "Testing invalid asset location.",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SupportRequest.objects.count(), 0)

        self.assertIn(
            "asset",
            response.context["form"].errors,
        )

    # TC04: Staff can view their own request

    def test_staff_can_view_own_request(self):
        support_request = self.create_request()

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse(
                "support:request_detail",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 200)

    # TC05: Staff cannot view another employee's request

    def test_staff_cannot_view_another_users_request(self):
        other_staff = self.create_user(
            "other_staff",
            "otherstaff@hoteltechassist.com.au",
            self.staff_role,
        )

        support_request = self.create_request(
            reporter=other_staff
        )

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse(
                "support:request_detail",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    # TC06: Staff cannot update request status

    def test_staff_cannot_update_status(self):
        support_request = self.create_request()

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            ),
            {
                "status": "IN_PROGRESS",
                "details": "Unauthorised attempt.",
            },
        )

        self.assertEqual(response.status_code, 403)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.OPEN,
        )

    # TC07: Manager assigns a technician

    def test_manager_can_assign_technician(self):
        support_request = self.create_request()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:assign_technician",
                args=[support_request.pk],
            ),
            {
                "technician": self.technician.pk,
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.assigned_to,
            self.technician,
        )

        self.assertTrue(
            support_request.activities.filter(
                activity_type="ASSIGNED"
            ).exists()
        )

    # TC08: Technician can view an assigned request

    def test_technician_can_view_assigned_request(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        self.client.force_login(self.technician)

        response = self.client.get(
            reverse(
                "support:request_detail",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 200)

    # TC09: Technician cannot view another technician's request

    def test_technician_cannot_view_other_assignment(self):
        support_request = self.create_request(
            assigned_to=self.other_technician
        )

        self.client.force_login(self.technician)

        response = self.client.get(
            reverse(
                "support:request_detail",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    # TC10: Technician updates an assigned request

    def test_technician_can_update_assigned_request(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            ),
            {
                "status": "IN_PROGRESS",
                "details": "Investigating the issue.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.IN_PROGRESS,
        )

        self.assertTrue(
            support_request.activities.filter(
                activity_type="STATUS_UPDATED",
                user=self.technician,
            ).exists()
        )

    # TC11: Technician cannot submit CLOSED status

    def test_technician_cannot_submit_closed_status(self):
        support_request = self.create_request(
            assigned_to=self.technician,
            status=SupportRequest.Status.IN_PROGRESS,
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            ),
            {
                "status": "CLOSED",
                "details": "Attempted unauthorised closure.",
            },
        )

        self.assertEqual(response.status_code, 200)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.IN_PROGRESS,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC12: Explanatory notes are mandatory

    def test_empty_status_notes_are_rejected(self):
        support_request = self.create_request(
            assigned_to=self.technician,
            status=SupportRequest.Status.IN_PROGRESS,
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            ),
            {
                "status": "ON_HOLD",
                "details": "",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].errors
        )

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.IN_PROGRESS,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC13: Manager can close a resolved request

    def test_manager_can_close_resolved_request(self):
        support_request = self.create_request(
            assigned_to=self.technician,
            status=SupportRequest.Status.RESOLVED,
        )

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            ),
            {
                "status": "CLOSED",
                "details": "Resolution verified with staff.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.CLOSED,
        )

    # TC14: Closed requests cannot be reopened

    def test_closed_request_is_terminal(self):
        support_request = self.create_request(
            assigned_to=self.technician,
            status=SupportRequest.Status.CLOSED,
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse(
                "support:update_status",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.status,
            SupportRequest.Status.CLOSED,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC15: Support Requests displays linked and unlinked assets.

    def test_request_list_displays_asset_links_and_unlinked_requests(self):

        # Create one request associated with a registered asset.
        linked_request = self.create_request()

        # Create another request without an associated asset.
        unlinked_request = SupportRequest.objects.create(
            reporter=self.staff,
            assigned_to=None,
            asset=None,
            location=self.front_desk,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.OPEN,
            description="Location-wide network disruption.",
        )

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("support:request_list")
        )

        self.assertEqual(response.status_code, 200)

        # Both requests must be visible to their reporter.
        self.assertContains(
            response,
            f"#{linked_request.pk}",
        )

        self.assertContains(
            response,
            f"#{unlinked_request.pk}",
        )

        # The associated asset must display its tag and correct link.
        asset_url = reverse(
            "inventory:asset_detail",
            args=[self.asset.pk],
        )

        self.assertContains(
            response,
            "TEST-LAP-001",
        )

        self.assertContains(
            response,
            f'href="{asset_url}"',
        )

        # Requests without an associated asset must be labelled.
        self.assertContains(
            response,
            "Not linked",
        )

    # TC16: Support Requests pagination displays 20 records per page.

    def test_support_request_list_paginates_twenty_records(self):

        for index in range(21):
            SupportRequest.objects.create(
                reporter=self.staff,
                assigned_to=None,
                asset=self.asset,
                location=self.front_desk,
                priority=SupportRequest.Priority.MEDIUM,
                status=SupportRequest.Status.OPEN,
                description=f"Pagination fixture {index:02d}.",
            )

        self.client.force_login(self.staff)

        url = reverse("support:request_list")

        first_response = self.client.get(url)

        self.assertEqual(first_response.status_code, 200)

        first_page = first_response.context["requests"]

        self.assertEqual(first_page.paginator.count, 21)
        self.assertEqual(len(first_page), 20)
        self.assertEqual(first_page.number, 1)
        self.assertTrue(first_page.has_next())

        self.assertContains(
            first_response,
            "page=2#support-request-results",
        )

        second_response = self.client.get(
            url,
            {"page": "2"},
        )

        self.assertEqual(second_response.status_code, 200)

        second_page = second_response.context["requests"]

        self.assertEqual(len(second_page), 1)
        self.assertEqual(second_page.number, 2)
        self.assertFalse(second_page.has_next())

        self.assertEqual(
            second_page[0].description,
            "Pagination fixture 00.",
        )

    # TC17: Support Requests can be sorted by priority in both directions.

    def test_support_requests_can_be_sorted_by_priority(self):

        low_request = self.create_request()
        low_request.priority = SupportRequest.Priority.LOW
        low_request.save(update_fields=["priority"])

        critical_request = self.create_request()
        critical_request.priority = SupportRequest.Priority.CRITICAL
        critical_request.save(update_fields=["priority"])

        self.client.force_login(self.staff)

        url = reverse("support:request_list")

        ascending_response = self.client.get(
            url,
            {"sort": "priority", "direction": "asc"},
        )

        self.assertEqual(ascending_response.status_code, 200)

        ascending_requests = list(
            ascending_response.context["requests"]
        )

        self.assertEqual(
            [item.priority for item in ascending_requests],
            [
                SupportRequest.Priority.LOW,
                SupportRequest.Priority.CRITICAL,
            ],
        )

        self.assertEqual(
            ascending_response.context["sort_by"],
            "priority",
        )

        descending_response = self.client.get(
            url,
            {"sort": "priority", "direction": "desc"},
        )

        descending_requests = list(
            descending_response.context["requests"]
        )

        self.assertEqual(
            [item.priority for item in descending_requests],
            [
                SupportRequest.Priority.CRITICAL,
                SupportRequest.Priority.LOW,
            ],
        )

    # TC18: Manager can update request priority.

    def test_manager_can_update_request_priority(self):
        support_request = self.create_request()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "The issue affects critical hotel operations.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.CRITICAL,
        )

        activity = support_request.activities.get(
            activity_type="PRIORITY_UPDATED"
        )

        self.assertEqual(activity.user, self.manager)
        self.assertEqual(
            activity.details,
            "Priority changed from High to Critical. "
            "Reason: The issue affects critical hotel operations.",
        )

    # TC19: Administrator can update request priority.

    def test_administrator_can_update_request_priority(self):
        support_request = self.create_request()

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.LOW,
                "details": "The issue has been reassessed as low impact.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.LOW,
        )

        self.assertTrue(
            support_request.activities.filter(
                activity_type="PRIORITY_UPDATED",
                user=self.admin,
            ).exists()
        )

    # TC20: Assigned Technician can update request priority.

    def test_assigned_technician_can_update_request_priority(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "Investigation identified a critical operational impact.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.CRITICAL,
        )

        self.assertTrue(
            support_request.activities.filter(
                activity_type="PRIORITY_UPDATED",
                user=self.technician,
            ).exists()
        )

    # TC21: Technician cannot update another technician's request.

    def test_technician_cannot_update_another_technicians_priority(self):
        support_request = self.create_request(
            assigned_to=self.other_technician
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "Unauthorised priority change.",
            },
        )

        self.assertEqual(response.status_code, 404)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC22: Technician cannot update an unassigned request.

    def test_technician_cannot_update_unassigned_request_priority(self):
        support_request = self.create_request(
            assigned_to=None
        )

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "Unauthorised priority change.",
            },
        )

        self.assertEqual(response.status_code, 404)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

    # TC23: Staff cannot change priority after submission.

    def test_staff_cannot_update_request_priority(self):
        support_request = self.create_request()

        activity_count = support_request.activities.count()

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "Unauthorised staff priority change.",
            },
        )

        self.assertEqual(response.status_code, 403)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC24: Closed requests cannot have their priority changed.

    def test_closed_request_priority_cannot_be_changed(self):
        support_request = self.create_request(
            status=SupportRequest.Status.CLOSED
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "Attempted change to a closed request.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC25: Invalid priority values are rejected.

    def test_invalid_priority_value_is_rejected(self):
        support_request = self.create_request()

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": "URGENT",
                "details": "Testing an invalid priority value.",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "priority",
            response.context["form"].errors,
        )

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC26: Priority changes require an explanatory reason.

    def test_empty_priority_update_reason_is_rejected(self):
        support_request = self.create_request()

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.CRITICAL,
                "details": "",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "details",
            response.context["form"].errors,
        )

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC27: Selecting the existing priority does not create duplicate activity.

    def test_unchanged_priority_does_not_create_activity(self):
        support_request = self.create_request()

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:update_priority",
                args=[support_request.pk],
            ),
            {
                "priority": SupportRequest.Priority.HIGH,
                "details": "No actual priority change.",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.priority,
            SupportRequest.Priority.HIGH,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC28: Update Priority action respects role and request status.

    def test_update_priority_action_respects_permissions(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        detail_url = reverse(
            "support:request_detail",
            args=[support_request.pk],
        )

        # Staff can view their own request but cannot change priority.
        self.client.force_login(self.staff)

        staff_response = self.client.get(detail_url)

        self.assertEqual(staff_response.status_code, 200)

        self.assertNotContains(
            staff_response,
            "Update Priority",
        )

        # Assigned Technician can change priority.
        self.client.force_login(self.technician)

        technician_response = self.client.get(detail_url)

        self.assertEqual(technician_response.status_code, 200)

        self.assertContains(
            technician_response,
            "Update Priority",
        )

        # Manager can change priority.
        self.client.force_login(self.manager)

        manager_response = self.client.get(detail_url)

        self.assertContains(
            manager_response,
            "Update Priority",
        )

        # Administrator can change priority.
        self.client.force_login(self.admin)

        admin_response = self.client.get(detail_url)

        self.assertContains(
            admin_response,
            "Update Priority",
        )

        # Closed requests must not display the action.
        support_request.status = SupportRequest.Status.CLOSED
        support_request.save(update_fields=["status"])

        self.client.force_login(self.manager)

        closed_response = self.client.get(detail_url)

        self.assertEqual(closed_response.status_code, 200)

        self.assertNotContains(
            closed_response,
            "Update Priority",
        )

    # TC29: Support Requests displays and sorts reporters correctly.

    def test_support_requests_display_and_sort_reporters(self):
        other_reporter = self.create_user(
            "alpha_reporter",
            "alpha.reporter@hoteltechassist.com.au",
            self.staff_role,
        )

        self.create_request(reporter=other_reporter)
        self.create_request(reporter=self.manager)
        self.create_request(reporter=self.admin)

        url = reverse("support:request_list")

        # Managers and Administrators can view all three requests.
        for user in (self.manager, self.admin):
            self.client.force_login(user)

            response = self.client.get(url)

            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Reporter")
            self.assertContains(response, "You")

            # The logged-in user's own request must be labelled You.
            self.assertContains(
                response,
                other_reporter.username,
            )

            other_user = (
                self.admin
                if user == self.manager
                else self.manager
            )

            self.assertContains(
                response,
                other_user.username,
            )

            # Ascending order uses reporter usernames.
            ascending_response = self.client.get(
                url,
                {"sort": "reporter", "direction": "asc"},
            )

            self.assertEqual(
                ascending_response.status_code,
                200,
            )

            ascending_reporters = [
                item.reporter.username
                for item in ascending_response.context["requests"]
            ]

            self.assertEqual(
                ascending_reporters,
                ["admin", "alpha_reporter", "manager"],
            )

            self.assertEqual(
                ascending_response.context["sort_by"],
                "reporter",
            )

            # Descending order reverses the reporter usernames.
            descending_response = self.client.get(
                url,
                {"sort": "reporter", "direction": "desc"},
            )

            self.assertEqual(
                descending_response.status_code,
                200,
            )

            descending_reporters = [
                item.reporter.username
                for item in descending_response.context["requests"]
            ]

            self.assertEqual(
                descending_reporters,
                ["manager", "alpha_reporter", "admin"],
            )

    # TC30: New support requests receive a submission timestamp.

    def test_new_support_request_receives_created_at_timestamp(self):
        before_creation = timezone.now()

        support_request = self.create_request()

        after_creation = timezone.now()

        self.assertIsNotNone(support_request.created_at)
        self.assertGreaterEqual(
            support_request.created_at,
            before_creation,
        )
        self.assertLessEqual(
            support_request.created_at,
            after_creation,
        )

    # TC31: Historical timestamp backfill uses the earliest CREATED activity.

    def test_created_at_backfill_uses_earliest_created_activity(self):
        support_request = self.create_request()
        request_without_activity = self.create_request()

        earlier_timestamp = timezone.now() - timedelta(days=2)
        later_timestamp = timezone.now() - timedelta(days=1)

        earlier_activity = RequestActivity.objects.create(
            request=support_request,
            user=self.staff,
            activity_type="CREATED",
            details="Earlier creation activity.",
        )

        later_activity = RequestActivity.objects.create(
            request=support_request,
            user=self.staff,
            activity_type="CREATED",
            details="Later creation activity.",
        )

        RequestActivity.objects.filter(
            pk=earlier_activity.pk
        ).update(recorded_at=earlier_timestamp)

        RequestActivity.objects.filter(
            pk=later_activity.pk
        ).update(recorded_at=later_timestamp)

        # Simulate legacy records before the migration backfill.
        SupportRequest.objects.filter(
            pk__in=[
                support_request.pk,
                request_without_activity.pk,
            ]
        ).update(created_at=None)

        migration = import_module(
            "support.migrations.0003_supportrequest_created_at"
        )

        migration.backfill_created_at(
            apps,
            SimpleNamespace(connection=connection),
        )

        support_request.refresh_from_db()
        request_without_activity.refresh_from_db()

        self.assertEqual(
            support_request.created_at,
            earlier_timestamp,
        )

        self.assertIsNone(
            request_without_activity.created_at
        )

    # TC32: Support Requests sorts by submission timestamp and handles requests whose historical submission date is unavailable.

    def test_support_requests_sort_by_submission_timestamp(self):
        oldest_request = self.create_request()
        newest_request = self.create_request()
        undated_request = self.create_request()

        oldest_timestamp = timezone.now() - timedelta(days=2)
        newest_timestamp = timezone.now() - timedelta(days=1)

        SupportRequest.objects.filter(
            pk=oldest_request.pk
        ).update(created_at=oldest_timestamp)

        SupportRequest.objects.filter(
            pk=newest_request.pk
        ).update(created_at=newest_timestamp)

        SupportRequest.objects.filter(
            pk=undated_request.pk
        ).update(created_at=None)

        self.client.force_login(self.manager)

        url = reverse("support:request_list")

        # Default ordering: newest first, undated requests last.
        default_response = self.client.get(url)

        self.assertEqual(default_response.status_code, 200)

        default_requests = list(
            default_response.context["requests"]
        )

        self.assertEqual(
            [item.pk for item in default_requests],
            [
                newest_request.pk,
                oldest_request.pk,
                undated_request.pk,
            ],
        )

        # Ascending chronological order, with NULL values last.
        ascending_response = self.client.get(
            url,
            {"sort": "request", "direction": "asc"},
        )

        self.assertEqual(ascending_response.status_code, 200)

        ascending_requests = list(
            ascending_response.context["requests"]
        )

        self.assertEqual(
            [item.pk for item in ascending_requests],
            [
                oldest_request.pk,
                newest_request.pk,
                undated_request.pk,
            ],
        )

        self.assertEqual(
            ascending_response.context["sort_by"],
            "request",
        )

        # Descending chronological order, with NULL values last.
        descending_response = self.client.get(
            url,
            {"sort": "request", "direction": "desc"},
        )

        self.assertEqual(descending_response.status_code, 200)

        descending_requests = list(
            descending_response.context["requests"]
        )

        self.assertEqual(
            [item.pk for item in descending_requests],
            [
                newest_request.pk,
                oldest_request.pk,
                undated_request.pk,
            ],
        )

        # Timestamp display and unavailable-date fallback.
        expected_timestamp = timezone.localtime(
            newest_timestamp
        ).strftime("%d %b %Y, %H:%M")

        self.assertContains(
            descending_response,
            expected_timestamp,
        )

        self.assertContains(
            descending_response,
            "Submission date unavailable",
        )

    # TC33: Roleless Django superusers retain request management controls.

    def test_roleless_superuser_can_access_request_controls(self):
        superuser = User.objects.create_superuser(
            username="superuser",
            work_email="superuser@hoteltechassist.com.au",
            password="TestPassword123!",
        )

        support_request = self.create_request()

        self.client.force_login(superuser)

        response = self.client.get(
            reverse(
                "support:request_detail",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Assign Technician")
        self.assertContains(response, "Update Priority")
        self.assertContains(response, "Update Status")
        self.assertContains(response, "Record Activity")

    # TC34: Invalid activity submissions must not create activity records.

    def test_invalid_activity_submission_shows_error(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )
        activity_count = support_request.activities.count()

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:add_activity",
                args=[support_request.pk],
            ),
            {"details": ""},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

        messages_list = list(response.wsgi_request._messages)
        self.assertTrue(
            any(
                "Activity could not be recorded" in str(message)
                for message in messages_list
            )
        )

    # TC35: The activity endpoint must reject GET requests.

    def test_add_activity_rejects_get_request(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )
        activity_count = support_request.activities.count()

        self.client.force_login(self.technician)

        response = self.client.get(
            reverse(
                "support:add_activity",
                args=[support_request.pk],
            )
        )

        self.assertEqual(response.status_code, 405)
        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC36: Reassigning the same technician does not create duplicate activity.

    def test_unchanged_technician_assignment_does_not_create_activity(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:assign_technician",
                args=[support_request.pk],
            ),
            {
                "technician": self.technician.pk,
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.assigned_to,
            self.technician,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

        messages_list = list(response.wsgi_request._messages)

        self.assertTrue(
            any(
                "already assigned" in str(message)
                for message in messages_list
            )
        )

    # TC37: Inactive technicians cannot be assigned to support requests.

    def test_inactive_technician_assignment_is_rejected(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        inactive_technician = self.create_user(
            "inactive_technician",
            "inactive@hoteltechassist.com.au",
            self.technician_role,
        )
        inactive_technician.is_active = False
        inactive_technician.save(update_fields=["is_active"])

        activity_count = support_request.activities.count()

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "support:assign_technician",
                args=[support_request.pk],
            ),
            {
                "technician": inactive_technician.pk,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "technician",
            response.context["form"].errors,
        )

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.assigned_to,
            self.technician,
        )

        self.assertEqual(
            support_request.activities.count(),
            activity_count,
        )

    # TC38: Assigned Technician can successfully submit an activity note.

    def test_assigned_technician_can_submit_activity_note(self):
        support_request = self.create_request(
            assigned_to=self.technician
        )

        activity_details = (
            "Checked the workstation and identified "
            "a network connectivity issue."
        )

        self.client.force_login(self.technician)

        response = self.client.post(
            reverse(
                "support:add_activity",
                args=[support_request.pk],
            ),
            {"details": activity_details},
        )

        self.assertEqual(response.status_code, 302)

        activity = support_request.activities.get(
            activity_type="NOTE"
        )

        self.assertEqual(activity.user, self.technician)
        self.assertEqual(activity.request, support_request)
        self.assertEqual(activity.details, activity_details)

    # TC39: All authorised non-Staff roles can submit support requests.

    def test_technician_manager_and_admin_can_submit_requests(self):
        authorised_users = (
            self.technician,
            self.manager,
            self.admin,
        )

        for user in authorised_users:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.post(
                    reverse("support:create_request"),
                    {
                        "location": self.front_desk.pk,
                        "asset": self.asset.pk,
                        "priority": "HIGH",
                        "description": (
                            f"Request submitted by {user.username}."
                        ),
                    },
                )

                self.assertEqual(response.status_code, 302)

                support_request = SupportRequest.objects.get(
                    reporter=user,
                )

                self.assertEqual(
                    support_request.status,
                    SupportRequest.Status.OPEN,
                )
                self.assertIsNone(support_request.assigned_to)

                self.assertTrue(
                    support_request.activities.filter(
                        activity_type="CREATED",
                        user=user,
                    ).exists()
                )

    # TC40: Administrator can assign a technician to a request.

    def test_administrator_can_assign_technician(self):
        support_request = self.create_request()

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "support:assign_technician",
                args=[support_request.pk],
            ),
            {
                "technician": self.technician.pk,
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertEqual(
            support_request.assigned_to,
            self.technician,
        )

        activity = support_request.activities.get(
            activity_type="ASSIGNED",
        )

        self.assertEqual(activity.user, self.admin)
        self.assertEqual(
            activity.details,
            f"Assigned to {self.technician.username}.",
        )

    # TC41: Administrator can remove an existing technician assignment.

    def test_administrator_can_unassign_technician(self):
        support_request = self.create_request(
            assigned_to=self.technician,
        )

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "support:assign_technician",
                args=[support_request.pk],
            ),
            {
                "technician": "",
            },
        )

        self.assertEqual(response.status_code, 302)

        support_request.refresh_from_db()

        self.assertIsNone(support_request.assigned_to)

        activity = support_request.activities.get(
            activity_type="ASSIGNED",
        )

        self.assertEqual(activity.user, self.admin)
        self.assertEqual(
            activity.details,
            "Technician assignment removed.",
        )

    # TC42: Status transitions follow the complete role-based permission matrix.

    def test_status_transition_matrix_for_all_roles(self):
        expected_transitions = {
            Roles.STAFF: {
                SupportRequest.Status.OPEN: (),
                SupportRequest.Status.IN_PROGRESS: (),
                SupportRequest.Status.ON_HOLD: (),
                SupportRequest.Status.RESOLVED: (),
                SupportRequest.Status.CLOSED: (),
            },
            Roles.TECHNICIAN: {
                SupportRequest.Status.OPEN: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.ON_HOLD,
                ),
                SupportRequest.Status.IN_PROGRESS: (
                    SupportRequest.Status.ON_HOLD,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.ON_HOLD: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.RESOLVED: (),
                SupportRequest.Status.CLOSED: (),
            },
            Roles.MANAGER: {
                SupportRequest.Status.OPEN: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.ON_HOLD,
                ),
                SupportRequest.Status.IN_PROGRESS: (
                    SupportRequest.Status.ON_HOLD,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.ON_HOLD: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.RESOLVED: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.CLOSED,
                ),
                SupportRequest.Status.CLOSED: (),
            },
            Roles.ADMINISTRATOR: {
                SupportRequest.Status.OPEN: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.ON_HOLD,
                ),
                SupportRequest.Status.IN_PROGRESS: (
                    SupportRequest.Status.ON_HOLD,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.ON_HOLD: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.RESOLVED,
                ),
                SupportRequest.Status.RESOLVED: (
                    SupportRequest.Status.IN_PROGRESS,
                    SupportRequest.Status.CLOSED,
                ),
                SupportRequest.Status.CLOSED: (),
            },
        }

        users = {
            Roles.STAFF: self.staff,
            Roles.TECHNICIAN: self.technician,
            Roles.MANAGER: self.manager,
            Roles.ADMINISTRATOR: self.admin,
        }

        for role, statuses in expected_transitions.items():
            user = users[role]

            for current_status, expected in statuses.items():
                with self.subTest(
                    role=role,
                    current_status=current_status,
                ):
                    actual = permitted_status_transitions(
                        user,
                        current_status,
                    )

                    self.assertEqual(
                        actual,
                        expected,
                    )