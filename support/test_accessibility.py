import re
from html.parser import HTMLParser
from pathlib import Path

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from accounts.models import Role, User
from accounts.permissions import Roles
from inventory.models import Asset, AssetCategory, Location


class RenderedHTMLInspector(HTMLParser):
    """Collect rendered HTML elements for accessibility assertions."""

    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append({
            "tag": tag,
            **dict(attrs),
        })

    def elements_with_id(self, element_id):
        return [
            element
            for element in self.elements
            if element.get("id") == element_id
        ]

    def links_to(self, href):
        return [
            element
            for element in self.elements
            if element["tag"] == "a"
            and element.get("href") == href
        ]

    def fields_with_id(self, field_id):
        return [
            element
            for element in self.elements
            if element.get("id") == field_id
        ]


def parse_html(response):
    inspector = RenderedHTMLInspector()
    inspector.feed(response.content.decode("utf-8"))
    return inspector


def relative_luminance(hex_colour):
    """Calculate WCAG relative luminance from a six-digit hex colour."""

    colour = hex_colour.lstrip("#")

    if len(colour) != 6:
        raise ValueError(
            f"Expected a six-digit hex colour, received {hex_colour!r}."
        )

    channels = [
        int(colour[index:index + 2], 16) / 255
        for index in (0, 2, 4)
    ]

    linear_channels = [
        channel / 12.92
        if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]

    return (
        0.2126 * linear_channels[0]
        + 0.7152 * linear_channels[1]
        + 0.0722 * linear_channels[2]
    )


def contrast_ratio(first, second):
    first_luminance = relative_luminance(first)
    second_luminance = relative_luminance(second)

    lighter = max(first_luminance, second_luminance)
    darker = min(first_luminance, second_luminance)

    return (lighter + 0.05) / (darker + 0.05)


class AccessibilityColourContrastTests(SimpleTestCase):
    """Accessibility regression tests for central colour tokens."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        base_template = (
            Path(__file__).resolve().parent
            / "templates"
            / "support"
            / "base.html"
        )

        cls.base_css = base_template.read_text(encoding="utf-8")

        declarations = re.findall(
            r"--([a-zA-Z0-9_-]+)\s*:\s*(#[0-9a-fA-F]{6})",
            cls.base_css,
        )

        cls.tokens = {
            name: value.upper()
            for name, value in declarations
        }

    def require_token(self, token_name):
        self.assertIn(
            token_name,
            self.tokens,
            msg=(
                f"Missing CSS custom property --{token_name} "
                "in support/templates/support/base.html."
            ),
        )

        return self.tokens[token_name]

    # AT01: Muted text meets WCAG AA normal-text contrast.

    def test_muted_text_meets_normal_text_contrast(self):
        muted = self.require_token("text-muted")

        light_surfaces = (
            "#FFFFFF",
            "#FFFCF4",
            "#F5EFEA",
            "#EDE3DC",
        )

        for surface in light_surfaces:
            with self.subTest(surface=surface):
                self.assertGreaterEqual(
                    contrast_ratio(muted, surface),
                    4.5,
                    msg=(
                        f"--text-muted has insufficient contrast "
                        f"against {surface}."
                    ),
                )

    # AT02: Interactive control borders meet non-text contrast.

    def test_control_border_meets_non_text_contrast(self):
        border = self.require_token("control-border")

        light_surfaces = (
            "#FFFFFF",
            "#FFFCF4",
            "#F5EFEA",
            "#EDE3DC",
        )

        for surface in light_surfaces:
            with self.subTest(surface=surface):
                self.assertGreaterEqual(
                    contrast_ratio(border, surface),
                    3.0,
                    msg=(
                        f"--control-border has insufficient contrast "
                        f"against {surface}."
                    ),
                )

    # AT03: Focus indicators meet non-text contrast.

    def test_focus_ring_meets_non_text_contrast(self):
        focus_ring = self.require_token("focus-ring")

        light_surfaces = (
            "#FFFFFF",
            "#FFFCF4",
            "#F5EFEA",
            "#EDE3DC",
        )

        for surface in light_surfaces:
            with self.subTest(surface=surface):
                self.assertGreaterEqual(
                    contrast_ratio(focus_ring, surface),
                    3.0,
                    msg=(
                        f"--focus-ring has insufficient contrast "
                        f"against {surface}."
                    ),
                )

    # AT04: Brand-yellow navigation accent contrasts with brown.

    def test_brand_yellow_contrasts_with_dark_navigation(self):
        brand_yellow = self.require_token("brand-yellow")
        brand_brown = self.require_token("brand-brown")

        self.assertGreaterEqual(
            contrast_ratio(brand_yellow, brand_brown),
            3.0,
            msg=(
                "The yellow navigation accent must contrast "
                "sufficiently with the dark brown navigation surface."
            ),
        )


class AccessibilityRenderedPageTests(TestCase):
    """Accessibility regression tests for rendered application pages."""

    @classmethod
    def setUpTestData(cls):
        manager_role = Role.objects.create(
            role_name=Roles.MANAGER,
        )

        staff_role = Role.objects.create(
            role_name=Roles.STAFF,
        )

        cls.manager = User.objects.create_user(
            username="accessibility_manager",
            work_email="accessibility.manager@example.com",
            password="TestPassword123!",
            role=manager_role,
        )

        cls.staff = User.objects.create_user(
            username="accessibility_staff",
            work_email="accessibility.staff@example.com",
            password="TestPassword123!",
            role=staff_role,
        )

        cls.location = Location.objects.create(
            location_code="ACCESSIBILITY-TEST",
        )

        cls.category = AssetCategory.objects.create(
            category_name="Accessibility Test Equipment",
        )

        cls.asset = Asset.objects.create(
            asset_tag="ACCESSIBILITY-001",
            category=cls.category,
            location=cls.location,
            asset_status=Asset.AssetStatus.ACTIVE,
        )

    def assert_skip_link_present(self, response):
        inspector = parse_html(response)

        skip_links = inspector.links_to("#main-content")

        self.assertTrue(
            skip_links,
            "The page must provide a skip link to the main content.",
        )

        self.assertTrue(
            any(
                "skip" in link.get("class", "").lower()
                for link in skip_links
            ),
            "The main-content link must be identified as a skip link.",
        )

        main_content = inspector.elements_with_id("main-content")

        self.assertTrue(
            main_content,
            "The skip link destination #main-content must exist.",
        )

    def assert_field_error_is_associated(
        self,
        response,
        field_id,
        error_id=None,
    ):
        inspector = parse_html(response)

        fields = inspector.fields_with_id(field_id)

        self.assertTrue(
            fields,
            f"Expected form field #{field_id} in the rendered page.",
        )

        error_id = error_id or f"{field_id}_error"

        error_elements = inspector.elements_with_id(error_id)

        self.assertTrue(
            error_elements,
            f"Expected an error element with id={error_id!r}.",
        )

        described_by = fields[0].get(
            "aria-describedby",
            "",
        ).split()

        self.assertIn(
            error_id,
            described_by,
            (
                f"Field #{field_id} must reference its error using "
                "aria-describedby."
            ),
        )

        self.assertEqual(
            fields[0].get("aria-invalid"),
            "true",
            f"Invalid field #{field_id} must expose aria-invalid=true.",
        )

    # AT05: Support Requests provides skip navigation and current-page state.

    def test_support_requests_page_has_skip_link_and_active_navigation(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("support:request_list"),
        )

        self.assertEqual(response.status_code, 200)
        self.assert_skip_link_present(response)

        inspector = parse_html(response)

        active_links = [
            link
            for link in inspector.links_to(
                reverse("support:request_list")
            )
            if link.get("aria-current") == "page"
        ]

        self.assertTrue(
            active_links,
            "The current Support Requests navigation link "
            "must expose aria-current='page'.",
        )

    # AT06: Assets Dashboard provides skip navigation and current-page state.

    def test_assets_page_has_skip_link_and_active_navigation(self):
        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("inventory:asset_list"),
        )

        self.assertEqual(response.status_code, 200)
        self.assert_skip_link_present(response)

        inspector = parse_html(response)

        active_links = [
            link
            for link in inspector.links_to(
                reverse("inventory:asset_list")
            )
            if link.get("aria-current") == "page"
        ]

        self.assertTrue(
            active_links,
            "The current Assets Dashboard navigation link "
            "must expose aria-current='page'.",
        )

    # AT07: Account Security provides skip navigation and current-page state.

    def test_security_dashboard_has_skip_link_and_active_navigation(self):
        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("security_dashboard"),
        )

        self.assertEqual(response.status_code, 200)
        self.assert_skip_link_present(response)

        inspector = parse_html(response)

        active_links = [
            link
            for link in inspector.links_to(
                reverse("security_dashboard")
            )
            if link.get("aria-current") == "page"
        ]

        self.assertTrue(
            active_links,
            "The current Account Security navigation link "
            "must expose aria-current='page'.",
        )

    # AT08: Invalid support request fields expose associated errors.

    def test_invalid_support_request_fields_have_associated_errors(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("support:create_request"),
            {
                "location": "",
                "asset": "",
                "priority": "",
                "description": "",
            },
        )

        self.assertEqual(response.status_code, 200)

        for field_id in (
            "id_location",
            "id_priority",
            "id_description",
        ):
            with self.subTest(field=field_id):
                self.assert_field_error_is_associated(
                    response,
                    field_id,
                )

    # AT09: Invalid login fields expose associated errors.

    def test_invalid_login_fields_have_associated_errors(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "",
                "password": "",
            },
        )

        self.assertEqual(response.status_code, 200)

        for field_id, error_id in (
            ("id_username", "username-error"),
            ("id_password", "password-error"),
        ):
            with self.subTest(field=field_id):
                self.assert_field_error_is_associated(
                    response,
                    field_id,
                    error_id,
                )

    # AT10: Invalid security date filters expose associated errors and alerts.

    def test_invalid_security_date_filter_has_associated_error(self):
        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("security_dashboard"),
            {
                "date_from": "2026-11-20",
                "date_to": "2026-11-10",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assert_field_error_is_associated(
            response,
            "id_date_to",
        )

        inspector = parse_html(response)

        alerts = [
            element
            for element in inspector.elements
            if element.get("role") == "alert"
        ]

        self.assertTrue(
            alerts,
            "Invalid security filter feedback must be announced "
            "through an alert region.",
        )
