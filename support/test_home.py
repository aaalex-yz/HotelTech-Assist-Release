from django.test import TestCase
from django.urls import reverse

from accounts.models import Role, User
from accounts.permissions import Roles


class HomeRedirectTests(TestCase):

    def setUp(self):
        self.staff_role = Role.objects.create(
            role_name=Roles.STAFF
        )

        self.staff = User.objects.create_user(
            username="homepage_staff",
            work_email="homepage_staff@hoteltechassist.com.au",
            password="TestPassword123!",
            role=self.staff_role,
        )

    # HP01: Anonymous visitors are redirected to the login page.

    def test_home_redirects_anonymous_users_to_login(self):
        response = self.client.get(reverse("home"))

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False,
        )

    # HP02: Authenticated users are redirected to Support Requests.

    def test_home_redirects_authenticated_users_to_support_requests(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("home"))

        self.assertRedirects(
            response,
            reverse("support:request_list"),
            fetch_redirect_response=False,
        )