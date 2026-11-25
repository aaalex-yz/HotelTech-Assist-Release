from django.urls import path

from . import views
from . import error_views


app_name = "support"

urlpatterns = [
    path(
        "",
        views.request_list,
        name="request_list",
    ),
    path(
        "dashboard/",
        views.management_dashboard,
        name="management_dashboard",
    ),
    path(
        "create/",
        views.create_request,
        name="create_request",
    ),
    path(
        "<int:pk>/",
        views.request_detail,
        name="request_detail",
    ),
    path(
        "<int:pk>/assign/",
        views.assign_technician,
        name="assign_technician",
    ),
    path(
        "<int:pk>/priority/",
        views.update_request_priority,
        name="update_priority",
    ),
    path(
        "<int:pk>/status/",
        views.update_request_status,
        name="update_status",
    ),
    path(
        "<int:pk>/activity/",
        views.add_activity,
        name="add_activity",
    ),
        path(
        "preview/403/",
        error_views.preview_403,
        name="preview_403",
    ),
    path(
        "preview/404/",
        error_views.preview_404,
        name="preview_404",
    ),
    path(
        "preview/500/",
        error_views.preview_500,
        name="preview_500",
    ),
]
