
import ipaddress

from django.test import SimpleTestCase, override_settings

from accounts.client_ip import get_client_ip


class ClientIPResolutionTests(SimpleTestCase):

    # IP01: Direct connections use REMOTE_ADDR.

    @override_settings(TRUSTED_PROXY_CIDRS=())
    def test_direct_connection_uses_remote_addr(self):
        meta = {
            "REMOTE_ADDR": "203.0.113.10",
        }

        self.assertEqual(
            get_client_ip(meta),
            "203.0.113.10",
        )

    # IP02: Forwarded headers from untrusted sources are ignored.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_untrusted_source_cannot_spoof_forwarded_ip(self):
        meta = {
            "REMOTE_ADDR": "203.0.113.10",
            "HTTP_X_FORWARDED_FOR": "198.51.100.25",
        }

        self.assertEqual(
            get_client_ip(meta),
            "203.0.113.10",
        )

    # IP03: A trusted proxy can provide the original client IP.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_trusted_proxy_forwards_client_ip(self):
        meta = {
            "REMOTE_ADDR": "10.0.0.10",
            "HTTP_X_FORWARDED_FOR": "198.51.100.25",
        }

        self.assertEqual(
            get_client_ip(meta),
            "198.51.100.25",
        )

    # IP04: Multiple trusted proxies are processed right to left.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
            ipaddress.ip_network("10.0.0.11/32"),
        ),
    )
    def test_multiple_proxy_chain_identifies_original_client(self):
        meta = {
            "REMOTE_ADDR": "10.0.0.10",
            "HTTP_X_FORWARDED_FOR": (
                "198.51.100.25, 10.0.0.11"
            ),
        }

        self.assertEqual(
            get_client_ip(meta),
            "198.51.100.25",
        )

    # IP05: Malformed forwarded chains fall back to the direct peer.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_malformed_forwarded_header_uses_remote_addr(self):
        meta = {
            "REMOTE_ADDR": "10.0.0.10",
            "HTTP_X_FORWARDED_FOR": (
                "198.51.100.25, invalid-address"
            ),
        }

        self.assertEqual(
            get_client_ip(meta),
            "10.0.0.10",
        )

    # IP06: An invalid remote address returns None.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_invalid_remote_address_returns_none(self):
        meta = {
            "REMOTE_ADDR": "not-an-ip",
            "HTTP_X_FORWARDED_FOR": "198.51.100.25",
        }

        self.assertIsNone(
            get_client_ip(meta),
        )

    # IP07: A trusted proxy without a forwarding header uses its peer IP.

    @override_settings(
        TRUSTED_PROXY_CIDRS=(
            ipaddress.ip_network("10.0.0.10/32"),
        ),
    )
    def test_trusted_proxy_without_forwarded_header_uses_remote_addr(self):
        meta = {
            "REMOTE_ADDR": "10.0.0.10",
        }

        self.assertEqual(
            get_client_ip(meta),
            "10.0.0.10",
        )
