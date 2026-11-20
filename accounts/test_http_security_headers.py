import re

from django.test import TestCase
from django.urls import reverse


class HTTPSecurityHeadersTests(TestCase):

    def setUp(self):
        self.login_url = reverse("login")

    def get_login_response(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)

        return response

    # HDR01: Standard HTTP security headers are present.

    def test_standard_security_headers_are_present(self):
        response = self.get_login_response()

        expected_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "same-origin",
            "Cross-Origin-Opener-Policy": "same-origin",
        }

        for header, expected_value in expected_headers.items():
            with self.subTest(header=header):
                self.assertEqual(
                    response.headers.get(header),
                    expected_value,
                )

    # HDR02: CSP is actively enforced.

    def test_enforced_csp_header_is_present(self):
        response = self.get_login_response()

        self.assertIn(
            "Content-Security-Policy",
            response.headers,
        )

        self.assertNotIn(
            "Content-Security-Policy-Report-Only",
            response.headers,
        )

    # HDR03: Enforced CSP contains the required restrictions.

    def test_enforced_csp_policy_contains_required_directives(self):
        response = self.get_login_response()

        policy = response.headers[
            "Content-Security-Policy"
        ]

        expected_directives = (
            "default-src",
            "base-uri",
            "object-src",
            "frame-ancestors",
            "frame-src",
            "form-action",
            "script-src",
            "script-src-attr",
            "style-src",
            "style-src-attr",
            "img-src",
            "font-src",
            "connect-src",
        )

        for directive in expected_directives:
            with self.subTest(directive=directive):
                self.assertIn(directive, policy)

        self.assertNotIn(
            "'unsafe-inline'",
            policy,
        )

        self.assertNotIn(
            "'unsafe-eval'",
            policy,
        )

    # HDR04: Login CSS and JavaScript use valid CSP nonces.

    def test_login_inline_assets_have_valid_csp_nonces(self):
        response = self.get_login_response()

        html = response.content.decode("utf-8")

        policy = response.headers[
            "Content-Security-Policy"
        ]

        style_match = re.search(
            r"<style\b[^>]*nonce=\"([^\"]+)\"",
            html,
        )

        script_match = re.search(
            r"<script\b[^>]*nonce=\"([^\"]+)\"",
            html,
        )

        self.assertIsNotNone(
            style_match,
            "Login template style element is missing a CSP nonce.",
        )

        self.assertIsNotNone(
            script_match,
            "Login template script element is missing a CSP nonce.",
        )

        style_nonce = style_match.group(1)
        script_nonce = script_match.group(1)

        self.assertEqual(style_nonce, script_nonce)

        self.assertIn(
            f"'nonce-{style_nonce}'",
            policy,
        )

    # HDR05: CSP nonce changes between responses.

    def test_csp_nonce_changes_between_responses(self):

        first_response = self.get_login_response()
        second_response = self.get_login_response()

        first_html = first_response.content.decode("utf-8")
        second_html = second_response.content.decode("utf-8")

        first_nonce = re.search(
            r"<style\b[^>]*nonce=\"([^\"]+)\"",
            first_html,
        )

        second_nonce = re.search(
            r"<style\b[^>]*nonce=\"([^\"]+)\"",
            second_html,
        )

        self.assertIsNotNone(first_nonce)
        self.assertIsNotNone(second_nonce)

        self.assertNotEqual(
            first_nonce.group(1),
            second_nonce.group(1),
        )
