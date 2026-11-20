
import ipaddress

from django.conf import settings


def _parse_ip(value):
    """Parse an IP address, returning None when it is invalid."""

    if not value:
        return None

    try:
        return ipaddress.ip_address(value.strip())
    except (ValueError, AttributeError):
        return None


def _is_trusted_proxy(address):
    """Check whether an address belongs to a configured trusted proxy."""

    trusted_networks = getattr(
        settings,
        "TRUSTED_PROXY_CIDRS",
        (),
    )

    return any(
        address in network
        for network in trusted_networks
    )


def get_client_ip(meta):
    """
    Determine the client IP without trusting arbitrary forwarded headers.

    X-Forwarded-For is considered only when REMOTE_ADDR belongs to
    a configured trusted proxy.

    The forwarded chain is processed from right to left, skipping
    trusted proxies until the first untrusted address is found.
    """

    remote_address = _parse_ip(
        meta.get("REMOTE_ADDR", ""),
    )

    if remote_address is None:
        return None

    # Without a trusted immediate proxy, forwarded headers are ignored.
    if not _is_trusted_proxy(remote_address):
        return str(remote_address)

    forwarded_header = meta.get(
        "HTTP_X_FORWARDED_FOR",
        "",
    ).strip()

    if not forwarded_header:
        return str(remote_address)

    forwarded_addresses = []

    for value in forwarded_header.split(","):
        address = _parse_ip(value)

        # Reject an incomplete or malformed forwarding chain.
        if address is None:
            return str(remote_address)

        forwarded_addresses.append(address)

    # X-Forwarded-For order:
    # original client, proxy 1, proxy 2, ...
    address_chain = forwarded_addresses + [remote_address]

    # Walk backwards, skipping trusted proxies.
    for address in reversed(address_chain):
        if not _is_trusted_proxy(address):
            return str(address)

    # If no untrusted address exists, use the direct peer.
    return str(remote_address)
