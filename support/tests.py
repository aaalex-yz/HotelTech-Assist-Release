
from django.test import TestCase
from django.urls import reverse

from accounts.models import Role, User
from accounts.permissions import Roles
from inventory.models import Asset, AssetCategory, Location
from .models import RequestActivity, SupportRequest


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

    # TC02: Asset and location consistency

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

    # TC03: Staff can view their own request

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

    # TC04: Staff cannot view another employee's request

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

    # TC05: Staff cannot update request status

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

    # TC06: Manager assigns a technician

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

    # TC07: Technician can view an assigned request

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

    # TC08: Technician cannot view another technician's request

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

    # TC09: Technician updates an assigned request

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

    # TC10: Technician cannot submit CLOSED status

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

    # TC11: Explanatory notes are mandatory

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

    # TC12: Closed requests cannot be reopened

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

    # TC13: Closed requests cannot be reopened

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

    # TC14: Support Requests displays linked and unlinked assets.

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

    # TC15: Support Requests pagination displays 20 records per page.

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

    # TC16: Support Requests can be sorted by priority in both directions.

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
