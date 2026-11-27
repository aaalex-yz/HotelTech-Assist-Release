from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from accounts import views as account_views
from config import views as config_views


# Custom application error pages.
# Django uses these handlers when DEBUG=False.

handler403 = "support.error_views.permission_denied"
handler404 = "support.error_views.page_not_found"
handler500 = "support.error_views.server_error"


urlpatterns = [
    # Application homepage redirect.
    path("", config_views.home, name="home"),
    path("admin/", admin.site.urls),

    # Custom login with account lockout and security auditing.
    path(
        "accounts/login/",
        account_views.SecureLoginView.as_view(),
        name="login",
    ),

    # Account Security management.
    path(
        "accounts/security/",
        account_views.security_dashboard,
        name="security_dashboard",
    ),
    path(
        "accounts/security/<int:user_id>/unlock/",
        account_views.unlock_account,
        name="unlock_account",
    ),

    # Remaining Django authentication endpoints.
    path(
        "accounts/logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    path(
        "accounts/password_change/",
        auth_views.PasswordChangeView.as_view(),
        name="password_change",
    ),
    path(
        "accounts/password_change/done/",
        auth_views.PasswordChangeDoneView.as_view(),
        name="password_change_done",
    ),
    path(
        "accounts/password_reset/",
        auth_views.PasswordResetView.as_view(),
        name="password_reset",
    ),
    path(
        "accounts/password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "accounts/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "accounts/reset/done/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),

    path("support/", include("support.urls")),
    path("assets/", include("inventory.urls")),
]
