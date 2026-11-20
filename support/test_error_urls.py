from django.core.exceptions import PermissionDenied
from django.urls import path

from config.urls import urlpatterns as application_urlpatterns


def trigger_forbidden(request):
    raise PermissionDenied("Test-only forbidden request.")


def trigger_server_error(request):
    raise RuntimeError("Test-only simulated server error.")


urlpatterns = list(application_urlpatterns) + [
    path(
        "__test__/forbidden/",
        trigger_forbidden,
        name="test_forbidden",
    ),
    path(
        "__test__/server-error/",
        trigger_server_error,
        name="test_server_error",
    ),
]


handler403 = "support.error_views.permission_denied"
handler404 = "support.error_views.page_not_found"
handler500 = "support.error_views.server_error"
