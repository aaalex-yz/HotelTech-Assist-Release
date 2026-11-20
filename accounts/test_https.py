
import ipaddress

from django.test import SimpleTestCase, override_settings
from django.urls import reverse


class HTTPSConfigurationTests(SimpleTestCase):

    def setUp(self):
        self.login_url = reverse("login")

    # HTTPS01: Local HTTP development remains available.

    @override_settings(
        SECURE_SSL_REDIRECT=False,
        SECURE_HSTS_SECONDS=0,
    )
    def test_local_http_login_remains_available(self):

        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            "Strict-Transport-Security",
            response,
        )

    # HTTPS02: HTTP requests redirect when enforcement is enabled.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=0,
    )
    def test_http_request_redirects_to_https(self):

        response = self.client.get(
            self.login_url,
            secure=False,
        )

        self.assertEqual(response.status_code, 301)

        self.assertEqual(
            response["Location"],
            f"https://testserver{self.login_url}",
        )

    # HTTPS03: HTTPS requests are allowed and receive HSTS.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=3600,
    )
    def test_https_request_is_allowed_and_receives_hsts(self):

        response = self.client.get(
            self.login_url,
            secure=True,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response["Strict-Transport-Security"],
            "max-age=3600",
        )

    # HTTPS04: HSTS is not sent over an insecure connection.

    @override_settings(
        SECURE_SSL_REDIRECT=False,
        SECURE_HSTS_SECONDS=3600,
    )
    def test_hsts_header_is_not_sent_over_http(self):

        response = self.client.get(
            self.login_url,
            secure=False,
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            "Strict-Transport-Security",
            response,
        )

    # HTTPS05: Trusted proxies can report the original HTTPS scheme.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=3600,
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_trusted_proxy_https_header_is_accepted(self):

        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="10.0.0.10",
            HTTP_X_FORWARDED_PROTO="https",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response["Strict-Transport-Security"],
            "max-age=3600",
        )

    # HTTPS06: Untrusted sources cannot spoof HTTPS forwarding headers.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=0,
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_untrusted_source_cannot_spoof_https_header(self):

        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="203.0.113.10",
            HTTP_X_FORWARDED_PROTO="https",
        )

        self.assertEqual(response.status_code, 301)

    # HTTPS07: Comma-separated forwarded protocols are rejected.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=0,
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_trusted_proxy_must_send_exact_https_protocol(self):

        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="10.0.0.10",
            HTTP_X_FORWARDED_PROTO="https,http",
        )

        self.assertEqual(response.status_code, 301)

    # HTTPS08: Trusted proxy HTTP requests are redirected.

    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_HSTS_SECONDS=0,
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_trusted_proxy_http_request_is_redirected(self):

        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="10.0.0.10",
            HTTP_X_FORWARDED_PROTO="http",
        )

        self.assertEqual(response.status_code, 301)
