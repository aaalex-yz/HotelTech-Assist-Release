
from django.test import TestCase, RequestFactory

from accounts.models import User

from .table_sorting import apply_table_sorting


class TableSortingTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.first_user = User.objects.create_user(
            username="sorting_user_1",
            work_email="sorting1@test.com.au",
            password="TestPassword123!",
            first_name="Alex",
        )
        self.second_user = User.objects.create_user(
            username="sorting_user_2",
            work_email="sorting2@test.com.au",
            password="TestPassword123!",
            first_name="Alex",
        )
        self.third_user = User.objects.create_user(
            username="sorting_user_3",
            work_email="sorting3@test.com.au",
            password="TestPassword123!",
            first_name="Daniel",
        )

        self.sort_options = {
            "first_name": "first_name",
        }

    # TS01: Default sorting uses the tie-breaker for identical values.

    def test_default_sorting_applies_tie_breaker(self):
        request = self.factory.get("/")

        queryset, context = apply_table_sorting(
            User.objects.all(),
            request,
            self.sort_options,
            default_ordering="first_name",
            tie_breaker="pk",
        )

        self.assertEqual(
            list(queryset.values_list("pk", flat=True)),
            [
                self.first_user.pk,
                self.second_user.pk,
                self.third_user.pk,
            ],
        )

        self.assertIsNone(context["sort_by"])

    # TS02: Invalid sort parameters fall back to deterministic default ordering.

    def test_invalid_sort_falls_back_to_default_ordering(self):
        request = self.factory.get(
            "/",
            {"sort": "invalid_field"},
        )

        queryset, context = apply_table_sorting(
            User.objects.all(),
            request,
            self.sort_options,
            default_ordering="first_name",
            tie_breaker="pk",
        )

        self.assertEqual(
            list(queryset.values_list("pk", flat=True)),
            [
                self.first_user.pk,
                self.second_user.pk,
                self.third_user.pk,
            ],
        )

        self.assertIsNone(context["sort_by"])

    # TS03: Explicit sorting retains its tie-breaker behaviour.

    def test_explicit_sorting_applies_tie_breaker(self):
        request = self.factory.get(
            "/",
            {"sort": "first_name", "direction": "asc"},
        )

        queryset, context = apply_table_sorting(
            User.objects.all(),
            request,
            self.sort_options,
            default_ordering="first_name",
            tie_breaker="pk",
        )

        self.assertEqual(
            list(queryset.values_list("pk", flat=True)),
            [
                self.first_user.pk,
                self.second_user.pk,
                self.third_user.pk,
            ],
        )

        self.assertEqual(context["sort_by"], "first_name")
        self.assertEqual(context["sort_direction"], "asc")
