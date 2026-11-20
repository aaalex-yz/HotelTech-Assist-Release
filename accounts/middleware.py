import ipaddress

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect


class TrustedProxyHTTPSMiddleware:
    """
    Recognise HTTPS requests forwarded by explicitly trusted proxies.

    Only the immediate connection peer is checked. Forwarded protocol
    headers from untrusted sources are ignored.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        remote_address = request.META.get("REMOTE_ADDR", "")

        try:
            peer_ip = ipaddress.ip_address(remote_address)
        except ValueError:
            peer_ip = None

        trusted_networks = getattr(
            settings,
            "TRUSTED_PROXY_CIDRS",
            (),
        )

        trusted_peer = (
            peer_ip is not None
            and any(
                peer_ip in network
                for network in trusted_networks
            )
        )

        forwarded_protocol = request.META.get(
            "HTTP_X_FORWARDED_PROTO",
            "",
        ).strip().lower()

        # Accept only an exact HTTPS value from a trusted immediate peer.
        # Comma-separated values are deliberately rejected.
        if (
            trusted_peer
            and forwarded_protocol == "https"
            and request.META.get("wsgi.url_scheme") != "https"
        ):
            request.META["wsgi.url_scheme"] = "https"

        return self.get_response(request)


class LockedAccountMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        user = request.user

        if user.is_authenticated and user.is_locked:
            logout(request)

            messages.error(
                request,
                (
                    "Your account has been locked. "
                    "Please contact a Manager or Administrator "
                    "to request access restoration."
                ),
            )

            return redirect(settings.LOGIN_URL)

        return self.get_response(request)
