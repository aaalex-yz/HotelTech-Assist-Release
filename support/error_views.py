from django.shortcuts import render


def permission_denied(request, exception=None):
    """Render the custom HTTP 403 page."""

    return render(
        request,
        "errors/403.html",
        status=403,
    )


def csrf_failure(request, reason=""):
    """Render the custom HTTP 403 page on CSRF verification failure."""

    return render(
        request,
        "errors/403.html",
        status=403,
    )


def page_not_found(request, exception):
    """Render the custom HTTP 404 page."""

    return render(
        request,
        "errors/404.html",
        status=404,
    )


def server_error(request):
    """Render the custom HTTP 500 page without exposing details."""

    return render(
        request,
        "errors/500.html",
        status=500,
    )


# Preview routes for development, Lighthouse audits, and UI testing.
# These intentionally return HTTP 200 so auditing tools can analyze them.


def preview_403(request):
    return render(
        request,
        "errors/403.html",
    )


def preview_404(request):
    return render(
        request,
        "errors/404.html",
    )


def preview_500(request):
    return render(
        request,
        "errors/500.html",
    )