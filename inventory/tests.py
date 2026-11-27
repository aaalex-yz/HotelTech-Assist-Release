from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User
from accounts.permissions import Roles
from support.models import SupportRequest

from .models import Asset, AssetCategory, Location


class AssetWorkflowTests(TestCase):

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
            "staff@test.com",
            self.staff_role,
        )
        self.technician = self.create_user(
            "technician",
            "technician@test.com",
            self.technician_role,
        )
        self.manager = self.create_user(
            "manager",
            "manager@test.com",
            self.manager_role,
        )
        self.admin = self.create_user(
            "admin",
            "admin@test.com",
            self.admin_role,
        )

        # Locations and categories
        self.location = Location.objects.create(
            location_code="FRONT-DESK"
        )

        self.category = AssetCategory.objects.create(
            category_name="Computers and Laptops"
        )

        # Existing asset
        self.existing_asset = Asset.objects.create(
            asset_tag="HTA-LAP-001",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            work_email=email,
            password="TestPassword123!",
            role=role,
        )

    def registration_data(self, asset_tag):
        return {
            "asset_tag": asset_tag,
            "category": self.category.pk,
            "location": self.location.pk,
            "asset_status": Asset.AssetStatus.ACTIVE,
        }

    # IT01: All authorised roles can view the asset register

    def test_all_roles_can_view_asset_register(self):
        for user in (
            self.staff,
            self.technician,
            self.manager,
            self.admin,
        ):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse("inventory:asset_list")
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "HTA-LAP-001")

    # IT02: Unauthenticated users must log in

    def test_anonymous_users_are_redirected_to_login(self):
        response = self.client.get(
            reverse("inventory:asset_list")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    # IT03: Managers and Administrators can open the form

    def test_manager_and_admin_can_open_registration_form(self):
        for user in (self.manager, self.admin):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse("inventory:asset_create")
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn("form", response.context)

    # IT04: Staff and Technicians cannot open the form

    def test_staff_and_technicians_cannot_open_registration_form(self):
        for user in (self.staff, self.technician):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse("inventory:asset_create")
                )

                self.assertEqual(response.status_code, 403)

    # IT05: Staff and Technicians cannot submit registrations

    def test_staff_and_technicians_cannot_submit_registration(self):
        for user in (self.staff, self.technician):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.post(
                    reverse("inventory:asset_create"),
                    self.registration_data("HTA-UNAUTH-001"),
                )

                self.assertEqual(response.status_code, 403)

        self.assertFalse(
            Asset.objects.filter(
                asset_tag="HTA-UNAUTH-001"
            ).exists()
        )

    # IT06: Managers and Administrators can register assets

    def test_manager_and_admin_can_register_assets(self):
        test_cases = (
            (self.manager, "HTA-MGR-001"),
            (self.admin, "HTA-ADM-001"),
        )

        for user, asset_tag in test_cases:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.post(
                    reverse("inventory:asset_create"),
                    self.registration_data(asset_tag),
                )

                self.assertEqual(response.status_code, 302)

                asset = Asset.objects.get(
                    asset_tag=asset_tag
                )

                self.assertEqual(
                    asset.category,
                    self.category,
                )
                self.assertEqual(
                    asset.location,
                    self.location,
                )

    # IT07: Asset tags are converted to uppercase

    def test_asset_tags_are_normalised_to_uppercase(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:asset_create"),
            self.registration_data("hta-case-001"),
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Asset.objects.filter(
                asset_tag="HTA-CASE-001"
            ).exists()
        )

    # IT08: Duplicate asset tags are rejected

    def test_duplicate_asset_tags_are_rejected(self):
        self.client.force_login(self.manager)

        initial_count = Asset.objects.count()

        response = self.client.post(
            reverse("inventory:asset_create"),
            self.registration_data("hta-lap-001"),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "asset_tag",
            response.context["form"].errors,
        )

        self.assertEqual(
            Asset.objects.count(),
            initial_count,
        )

    # IT09: Registration button is restricted by role and placed in the dashboard hero

    def test_register_button_only_visible_to_manager_and_admin(self):
        allowed_users = (self.manager, self.admin)
        restricted_users = (self.staff, self.technician)
        create_url = reverse("inventory:asset_create")

        for user in allowed_users:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse("inventory:asset_list")
                )

                self.assertContains(response, "Register Asset", count=1)
                self.assertContains(
                    response,
                    f'<a href="{create_url}" class="button secondary yellow-hover">Register Asset</a>',
                    html=True,
                )

        for user in restricted_users:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse("inventory:asset_list")
                )

                self.assertNotContains(
                    response,
                    "Register Asset",
                )

    # IT10: Search by asset tag

    def test_search_by_asset_tag(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("inventory:asset_list"),
            {"q": "HTA-LAP-001"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HTA-LAP-001")

    # IT11: Search by asset category

    def test_search_by_category(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("inventory:asset_list"),
            {"q": "Computers"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HTA-LAP-001")

    # IT12: Search by hotel location

    def test_search_by_location(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("inventory:asset_list"),
            {"q": "FRONT-DESK"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HTA-LAP-001")

    # IT13: Case-insensitive partial search across fields

    def test_partial_search_matches_asset_tag_and_category(self):
        additional_category = AssetCategory.objects.create(
            category_name="Laptops and Accessories"
        )

        additional_asset = Asset.objects.create(
            asset_tag="HTA-OTHER-001",
            category=additional_category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("inventory:asset_list"),
            {"q": "lap"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HTA-LAP-001")
        self.assertContains(response, additional_asset.asset_tag)

    # IT14: No results, retained search term and clearing search

    def test_no_results_and_clear_search(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("inventory:asset_list"),
            {"q": "NONEXISTENT-999"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "No assets found matching",
        )

        self.assertContains(
            response,
            'value="NONEXISTENT-999"',
        )

        self.assertContains(
            response,
            'href="/assets/"',
        )

        # Simulate clicking the Clear link.
        clear_response = self.client.get(
            reverse("inventory:asset_list")
        )

        self.assertEqual(clear_response.status_code, 200)
        self.assertContains(clear_response, "HTA-LAP-001")


    # IT15: All authorised roles can view asset details

    def test_all_roles_can_view_asset_details(self):
        users = (
            self.staff,
            self.technician,
            self.manager,
            self.admin,
        )

        for user in users:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse(
                        "inventory:asset_detail",
                        args=[self.existing_asset.pk],
                    )
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "HTA-LAP-001")

                if user.role.role_name in (
                    Roles.MANAGER,
                    Roles.ADMINISTRATOR,
                ):
                    self.assertContains(response, "Edit Asset")
                else:
                    self.assertNotContains(response, "Edit Asset")

    # IT16: Managers and Administrators can update existing assets

    def test_manager_and_admin_can_update_existing_assets(self):
        test_cases = (
            (self.manager, Asset.AssetStatus.UNDER_MAINTENANCE),
            (self.admin, Asset.AssetStatus.ACTIVE),
        )

        initial_count = Asset.objects.count()

        for user, new_status in test_cases:
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                data = self.registration_data(
                    self.existing_asset.asset_tag
                )
                data["asset_status"] = new_status

                response = self.client.post(
                    reverse(
                        "inventory:asset_update",
                        args=[self.existing_asset.pk],
                    ),
                    data,
                )

                self.assertEqual(response.status_code, 302)

                self.existing_asset.refresh_from_db()

                self.assertEqual(
                    self.existing_asset.asset_tag,
                    "HTA-LAP-001",
                )
                self.assertEqual(
                    self.existing_asset.asset_status,
                    new_status,
                )

        self.assertEqual(Asset.objects.count(), initial_count)

    # IT17: Staff and Technicians cannot edit assets

    def test_staff_and_technicians_cannot_edit_assets(self):
        for user in (self.staff, self.technician):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                edit_url = reverse(
                    "inventory:asset_update",
                    args=[self.existing_asset.pk],
                )

                get_response = self.client.get(edit_url)
                self.assertEqual(get_response.status_code, 403)

                post_response = self.client.post(
                    edit_url,
                    self.registration_data("HTA-UNAUTH-001"),
                )
                self.assertEqual(post_response.status_code, 403)

        self.assertEqual(Asset.objects.count(), 1)

    # IT18: Duplicate tags are rejected when editing assets

    def test_duplicate_asset_tags_are_rejected_during_editing(self):
        second_asset = Asset.objects.create(
            asset_tag="HTA-LAP-002",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "inventory:asset_update",
                args=[second_asset.pk],
            ),
            self.registration_data("HTA-LAP-001"),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "asset_tag",
            response.context["form"].errors,
        )

        second_asset.refresh_from_db()

        self.assertEqual(
            second_asset.asset_tag,
            "HTA-LAP-002",
        )
        self.assertEqual(Asset.objects.count(), 2)

    # IT19: Operational status is mandatory during registration

    def test_new_asset_requires_operational_status(self):
        self.client.force_login(self.manager)

        data = self.registration_data("HTA-STATUS-001")
        data.pop("asset_status")

        initial_count = Asset.objects.count()

        response = self.client.post(
            reverse("inventory:asset_create"),
            data,
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "asset_status",
            response.context["form"].errors,
        )

        self.assertEqual(Asset.objects.count(), initial_count)

    # IT20: Existing operational status is preselected when editing

    def test_edit_form_preserves_existing_operational_status(self):
        maintenance_asset = Asset.objects.create(
            asset_tag="HTA-MAINT-001",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.UNDER_MAINTENANCE,
        )

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse(
                "inventory:asset_update",
                args=[maintenance_asset.pk],
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["form"]["asset_status"].value(),
            Asset.AssetStatus.UNDER_MAINTENANCE,
        )

        self.assertContains(response, "Edit Technology Asset")
        self.assertContains(response, "Save Changes")

    def create_support_request(
        self,
        description,
        reporter,
        assigned_to=None,
    ):
        return SupportRequest.objects.create(
            reporter=reporter,
            assigned_to=assigned_to,
            asset=self.existing_asset,
            location=self.location,
            priority=SupportRequest.Priority.MEDIUM,
            status=SupportRequest.Status.OPEN,
            description=description,
        )

    # IT21: Staff can only see requests they reported for an asset

    def test_staff_only_sees_own_asset_support_requests(self):
        other_staff = self.create_user(
            "other_staff",
            "other_staff@test.com",
            self.staff_role,
        )

        self.create_support_request(
            "STAFF-OWNED-HISTORY-REQUEST",
            reporter=self.staff,
            assigned_to=self.technician,
        )

        self.create_support_request(
            "OTHER-STAFF-HISTORY-REQUEST",
            reporter=other_staff,
            assigned_to=self.technician,
        )

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse(
                "inventory:asset_detail",
                args=[self.existing_asset.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "STAFF-OWNED-HISTORY-REQUEST",
        )
        self.assertNotContains(
            response,
            "OTHER-STAFF-HISTORY-REQUEST",
        )

    # IT22: Technicians can only see requests assigned to them

    def test_technician_only_sees_assigned_asset_support_requests(self):
        other_staff = self.create_user(
            "other_staff",
            "other_staff@test.com",
            self.staff_role,
        )

        other_technician = self.create_user(
            "other_technician",
            "other_technician@test.com",
            self.technician_role,
        )

        self.create_support_request(
            "TECHNICIAN-ASSIGNED-HISTORY-REQUEST",
            reporter=other_staff,
            assigned_to=self.technician,
        )

        self.create_support_request(
            "OTHER-TECHNICIAN-HISTORY-REQUEST",
            reporter=self.staff,
            assigned_to=other_technician,
        )

        self.create_support_request(
            "UNASSIGNED-HISTORY-REQUEST",
            reporter=self.staff,
            assigned_to=None,
        )

        self.client.force_login(self.technician)

        response = self.client.get(
            reverse(
                "inventory:asset_detail",
                args=[self.existing_asset.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "TECHNICIAN-ASSIGNED-HISTORY-REQUEST",
        )
        self.assertNotContains(
            response,
            "OTHER-TECHNICIAN-HISTORY-REQUEST",
        )
        self.assertNotContains(
            response,
            "UNASSIGNED-HISTORY-REQUEST",
        )

    # IT23: Managers and Administrators can see all asset requests

    def test_manager_and_admin_see_all_asset_support_requests(self):
        other_staff = self.create_user(
            "other_staff",
            "other_staff@test.com",
            self.staff_role,
        )

        other_technician = self.create_user(
            "other_technician",
            "other_technician@test.com",
            self.technician_role,
        )

        self.create_support_request(
            "MANAGER-ADMIN-STAFF-REQUEST",
            reporter=self.staff,
            assigned_to=self.technician,
        )

        self.create_support_request(
            "MANAGER-ADMIN-OTHER-STAFF-REQUEST",
            reporter=other_staff,
            assigned_to=other_technician,
        )

        self.create_support_request(
            "MANAGER-ADMIN-UNASSIGNED-REQUEST",
            reporter=other_staff,
            assigned_to=None,
        )

        for user in (self.manager, self.admin):
            with self.subTest(role=user.role.role_name):
                self.client.force_login(user)

                response = self.client.get(
                    reverse(
                        "inventory:asset_detail",
                        args=[self.existing_asset.pk],
                    )
                )

                self.assertEqual(response.status_code, 200)

                self.assertContains(
                    response,
                    "MANAGER-ADMIN-STAFF-REQUEST",
                )
                self.assertContains(
                    response,
                    "MANAGER-ADMIN-OTHER-STAFF-REQUEST",
                )
                self.assertContains(
                    response,
                    "MANAGER-ADMIN-UNASSIGNED-REQUEST",
                )
    # IT24: Asset Register pagination retains search filters.

    def test_asset_register_paginates_twenty_results_and_retains_search(self):

        for index in range(1, 22):
            Asset.objects.create(
                asset_tag=f"PAGE-LAP-{index:03d}",
                category=self.category,
                location=self.location,
                asset_status=Asset.AssetStatus.ACTIVE,
            )

        self.client.force_login(self.staff)

        url = reverse("inventory:asset_list")

        first_response = self.client.get(
            url,
            {"q": "PAGE"},
        )

        self.assertEqual(first_response.status_code, 200)

        first_page = first_response.context["assets"]

        self.assertEqual(first_page.paginator.count, 21)
        self.assertEqual(len(first_page), 20)
        self.assertEqual(first_page.number, 1)
        self.assertTrue(first_page.has_next())

        self.assertContains(
            first_response,
            "q=PAGE&amp;page=2#asset-results",
        )

        second_response = self.client.get(
            url,
            {"q": "PAGE", "page": "2"},
        )

        self.assertEqual(second_response.status_code, 200)

        second_page = second_response.context["assets"]

        self.assertEqual(len(second_page), 1)
        self.assertEqual(
            second_page[0].asset_tag,
            "PAGE-LAP-021",
        )

    # IT25: Asset Register supports ascending and descending sorting.

    def test_asset_register_can_sort_asset_tags_both_directions(self):

        Asset.objects.create(
            asset_tag="AAA-LAP-001",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        Asset.objects.create(
            asset_tag="ZZZ-LAP-001",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

        self.client.force_login(self.staff)

        url = reverse("inventory:asset_list")

        ascending_response = self.client.get(
            url,
            {"sort": "asset_tag", "direction": "asc"},
        )

        self.assertEqual(ascending_response.status_code, 200)

        ascending_tags = [
            asset.asset_tag
            for asset in ascending_response.context["assets"]
        ]

        self.assertEqual(
            ascending_tags,
            [
                "AAA-LAP-001",
                "HTA-LAP-001",
                "ZZZ-LAP-001",
            ],
        )

        descending_response = self.client.get(
            url,
            {"sort": "asset_tag", "direction": "desc"},
        )

        descending_tags = [
            asset.asset_tag
            for asset in descending_response.context["assets"]
        ]

        self.assertEqual(
            descending_tags,
            [
                "ZZZ-LAP-001",
                "HTA-LAP-001",
                "AAA-LAP-001",
            ],
        )

    # IT26: Asset support request history can be sorted by priority.

    def test_asset_support_history_can_be_sorted_by_priority(self):

        low_request = self.create_support_request(
            "Asset history sorting: low priority.",
            reporter=self.staff,
            assigned_to=self.technician,
        )
        low_request.priority = SupportRequest.Priority.LOW
        low_request.save(update_fields=["priority"])

        critical_request = self.create_support_request(
            "Asset history sorting: critical priority.",
            reporter=self.staff,
            assigned_to=self.technician,
        )
        critical_request.priority = SupportRequest.Priority.CRITICAL
        critical_request.save(update_fields=["priority"])

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse(
                "inventory:asset_detail",
                args=[self.existing_asset.pk],
            ),
            {
                "history_sort": "priority",
                "history_direction": "asc",
            },
        )

        self.assertEqual(response.status_code, 200)

        history = list(
            response.context["related_requests"]
        )

        self.assertEqual(
            [item.priority for item in history],
            [
                SupportRequest.Priority.LOW,
                SupportRequest.Priority.CRITICAL,
            ],
        )

        self.assertEqual(
            response.context["history_sorting"]["sort_by"],
            "priority",
        )

    # IT27: Asset Support Request History sorts by submission timestamp and displays unavailable dates for legacy records.

    def test_asset_support_history_sorts_by_submission_timestamp(self):
        oldest_request = self.create_support_request(
            "Asset history: oldest request.",
            reporter=self.staff,
            assigned_to=self.technician,
        )

        newest_request = self.create_support_request(
            "Asset history: newest request.",
            reporter=self.staff,
            assigned_to=self.technician,
        )

        undated_request = self.create_support_request(
            "Asset history: unavailable submission date.",
            reporter=self.staff,
            assigned_to=self.technician,
        )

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

        url = reverse(
            "inventory:asset_detail",
            args=[self.existing_asset.pk],
        )

        # Default ordering: newest first, undated requests last.
        default_response = self.client.get(url)

        self.assertEqual(default_response.status_code, 200)

        default_history = list(
            default_response.context["related_requests"]
        )

        self.assertEqual(
            [item.pk for item in default_history],
            [
                newest_request.pk,
                oldest_request.pk,
                undated_request.pk,
            ],
        )

        # Ascending chronological order.
        ascending_response = self.client.get(
            url,
            {
                "history_sort": "request",
                "history_direction": "asc",
            },
        )

        self.assertEqual(ascending_response.status_code, 200)

        ascending_history = list(
            ascending_response.context["related_requests"]
        )

        self.assertEqual(
            [item.pk for item in ascending_history],
            [
                oldest_request.pk,
                newest_request.pk,
                undated_request.pk,
            ],
        )

        self.assertEqual(
            ascending_response.context[
                "history_sorting"
            ]["sort_by"],
            "request",
        )

        # Descending chronological order.
        descending_response = self.client.get(
            url,
            {
                "history_sort": "request",
                "history_direction": "desc",
            },
        )

        self.assertEqual(descending_response.status_code, 200)

        descending_history = list(
            descending_response.context["related_requests"]
        )

        self.assertEqual(
            [item.pk for item in descending_history],
            [
                newest_request.pk,
                oldest_request.pk,
                undated_request.pk,
            ],
        )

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

    # IT28: Assets Dashboard KPI counts and navigation label

    def test_assets_dashboard_kpi_counts_and_navigation_label(self):
        url = reverse("inventory:asset_list")
        self.client.force_login(self.staff)

        # Verify zero counts across non-active statuses when only the initial active asset exists.
        initial_response = self.client.get(url)
        self.assertEqual(initial_response.status_code, 200)
        self.assertEqual(initial_response.context["total_registered_assets"], 1)
        self.assertEqual(initial_response.context["active_assets"], 1)
        self.assertEqual(initial_response.context["under_maintenance_assets"], 0)
        self.assertEqual(initial_response.context["inactive_assets"], 0)
        self.assertEqual(initial_response.context["retired_assets"], 0)

        # Verify primary navigation displays "Assets Dashboard" and marks it as the current page.
        self.assertRegex(
            initial_response.content.decode(),
            rf'<a\s+href="{url}"\s+aria-current="page"\s*>',
        )
        self.assertContains(initial_response, "Assets Dashboard")

        # Create assets across all statuses and enough records to span multiple pages.
        Asset.objects.create(
            asset_tag="HTA-MAINT-100",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.UNDER_MAINTENANCE,
        )
        Asset.objects.create(
            asset_tag="HTA-INACT-100",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.INACTIVE,
        )
        Asset.objects.create(
            asset_tag="HTA-RET-100",
            category=self.category,
            location=self.location,
            asset_status=Asset.AssetStatus.RETIRED,
        )
        for index in range(1, 20):
            Asset.objects.create(
                asset_tag=f"HTA-BULK-{index:03d}",
                category=self.category,
                location=self.location,
                asset_status=Asset.AssetStatus.ACTIVE,
            )

        # Verify unfiltered counts and rendered hero KPI labels and values.
        full_response = self.client.get(url)
        self.assertEqual(full_response.status_code, 200)
        self.assertEqual(full_response.context["total_registered_assets"], 23)
        self.assertEqual(full_response.context["active_assets"], 20)
        self.assertEqual(full_response.context["under_maintenance_assets"], 1)
        self.assertEqual(full_response.context["inactive_assets"], 1)
        self.assertEqual(full_response.context["retired_assets"], 1)

        html = full_response.content.decode()
        expected_cards = (
            ("Total Registered Assets", "23"),
            ("Active", "20"),
            ("Under Maintenance", "1"),
            ("Inactive", "1"),
            ("Retired", "1"),
        )
        for label, value in expected_cards:
            with self.subTest(label=label):
                self.assertIn(
                    f'<span class="asset-metric-label">{label}</span>',
                    html,
                )
                self.assertIn(
                    f'<span class="asset-metric-value">{value}</span>',
                    html,
                )

        # Verify KPI counts remain unchanged when a search filter is applied.
        filtered_response = self.client.get(url, {"q": "HTA-RET-100"})
        self.assertEqual(filtered_response.status_code, 200)
        self.assertEqual(len(filtered_response.context["assets"]), 1)
        self.assertEqual(filtered_response.context["total_registered_assets"], 23)
        self.assertEqual(filtered_response.context["active_assets"], 20)
        self.assertEqual(filtered_response.context["under_maintenance_assets"], 1)
        self.assertEqual(filtered_response.context["inactive_assets"], 1)
        self.assertEqual(filtered_response.context["retired_assets"], 1)

        # Verify KPI counts remain unchanged when viewing page 2.
        page_two_response = self.client.get(url, {"page": "2"})
        self.assertEqual(page_two_response.status_code, 200)
        self.assertEqual(page_two_response.context["assets"].number, 2)
        self.assertEqual(page_two_response.context["total_registered_assets"], 23)
        self.assertEqual(page_two_response.context["active_assets"], 20)
        self.assertEqual(page_two_response.context["under_maintenance_assets"], 1)
        self.assertEqual(page_two_response.context["inactive_assets"], 1)
        self.assertEqual(page_two_response.context["retired_assets"], 1)

    # IT29: Asset support request history paginates ten records and retains sorting.

    def test_asset_support_history_paginates_and_retains_sorting(self):
        requests = []

        for index in range(1, 12):
            requests.append(
                self.create_support_request(
                    f"PAGINATION-HISTORY-REQUEST-{index:02d}",
                    reporter=self.staff,
                    assigned_to=self.technician,
                )
            )

        self.client.force_login(self.manager)

        url = reverse(
            "inventory:asset_detail",
            args=[self.existing_asset.pk],
        )

        first_response = self.client.get(
            url,
            {
                "history_sort": "priority",
                "history_direction": "asc",
            },
        )

        self.assertEqual(first_response.status_code, 200)

        first_page = first_response.context["related_requests"]

        self.assertEqual(first_page.paginator.count, 11)
        self.assertEqual(len(first_page), 10)
        self.assertEqual(first_page.number, 1)
        self.assertTrue(first_page.has_next())

        self.assertContains(
            first_response,
            "history_sort=priority&amp;history_direction=asc&amp;history_page=2#support-request-history",
        )

        second_response = self.client.get(
            url,
            {
                "history_sort": "priority",
                "history_direction": "asc",
                "history_page": "2",
            },
        )

        self.assertEqual(second_response.status_code, 200)

        second_page = second_response.context["related_requests"]

        self.assertEqual(len(second_page), 1)
        self.assertEqual(second_page.number, 2)
        self.assertFalse(second_page.has_next())

        self.assertEqual(
            second_page[0].pk,
            requests[-1].pk,
        )

    # IT30: Asset support request history handles invalid page numbers.

    def test_asset_support_history_handles_invalid_page_numbers(self):
        for index in range(1, 12):
            self.create_support_request(
                f"INVALID-PAGE-HISTORY-REQUEST-{index:02d}",
                reporter=self.staff,
                assigned_to=self.technician,
            )

        self.client.force_login(self.manager)

        url = reverse(
            "inventory:asset_detail",
            args=[self.existing_asset.pk],
        )

        # An invalid page number falls back to the first page.
        invalid_response = self.client.get(
            url,
            {"history_page": "invalid"},
        )

        self.assertEqual(invalid_response.status_code, 200)
        self.assertEqual(
            invalid_response.context["related_requests"].number,
            1,
        )

        # A page number beyond the available range falls back to the last page.
        out_of_range_response = self.client.get(
            url,
            {"history_page": "999"},
        )

        self.assertEqual(out_of_range_response.status_code, 200)
        self.assertEqual(
            out_of_range_response.context["related_requests"].number,
            2,
        )
        self.assertEqual(
            len(out_of_range_response.context["related_requests"]),
            1,
        )