from django.test import TestCase, RequestFactory
from django.http import HttpResponse
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import AnonymousUser

from accounts.models import Role, User
from accounts.permissions import (
    Roles,
    role_required,
    user_has_role,
)


class RolePermissionTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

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

        self.staff = self.create_user(
            "staff1",
            "staff1@hoteltechassist.com.au",
            self.staff_role,
        )

        self.technician = self.create_user(
            "technician1",
            "technician1@hoteltechassist.com.au",
            self.technician_role,
        )

        self.manager = self.create_user(
            "manager1",
            "manager1@hoteltechassist.com.au",
            self.manager_role,
        )

        self.admin = self.create_user(
            "admin1",
            "admin1@hoteltechassist.com.au",
            self.admin_role,
        )

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            work_email=email,
            password="TestPassword123!",
            role=role,
        )

    # RBAC01: User has assigned role
    def test_user_has_correct_role(self):
        self.assertTrue(
            user_has_role(self.staff, Roles.STAFF)
        )

    # RBAC02: User cannot claim another role
    def test_user_cannot_claim_another_role(self):
        self.assertFalse(
            user_has_role(self.staff, Roles.MANAGER)
        )

    # RBAC03: User without assigned role is denied
    def test_user_without_role_is_denied(self):
        user = self.create_user(
            "norole",
            "norole@hoteltechassist.com.au",
            None,
        )

        self.assertFalse(
            user_has_role(user, Roles.STAFF)
        )

    # RBAC04: Anonymous user is denied role check
    def test_anonymous_user_is_denied(self):
        self.assertFalse(
            user_has_role(AnonymousUser(), Roles.ADMINISTRATOR)
        )

    # RBAC05: Manager can access manager-restricted view
    def test_manager_can_access_restricted_view(self):
        @role_required(Roles.MANAGER, Roles.ADMINISTRATOR)
        def restricted_view(request):
            return HttpResponse("Access granted")

        request = self.factory.get("/restricted/")
        request.user = self.manager

        response = restricted_view(request)

        self.assertEqual(response.status_code, 200)

    # RBAC06: Staff cannot access manager-restricted view
    def test_staff_cannot_access_manager_view(self):
        @role_required(Roles.MANAGER, Roles.ADMINISTRATOR)
        def restricted_view(request):
            return HttpResponse("Access granted")

        request = self.factory.get("/restricted/")
        request.user = self.staff

        with self.assertRaises(PermissionDenied):
            restricted_view(request)

    # RBAC07: Technician can access technician-restricted view
    def test_technician_can_access_technician_view(self):
        @role_required(Roles.TECHNICIAN, Roles.MANAGER)
        def restricted_view(request):
            return HttpResponse("Access granted")

        request = self.factory.get("/restricted/")
        request.user = self.technician

        response = restricted_view(request)

        self.assertEqual(response.status_code, 200)