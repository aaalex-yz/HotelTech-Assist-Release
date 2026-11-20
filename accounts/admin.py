
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.permissions import Roles, user_has_role
from .models import (
    AccountSecurityEvent,
    Department,
    Role,
    User,
)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("role_name", "description")
    search_fields = ("role_name",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "department_name",
        "contact_email",
    )
    search_fields = (
        "department_name",
        "contact_email",
    )


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "username",
        "work_email",
        "role",
        "department",
        "is_locked",
        "failed_login_attempts",
        "django_admin_access",
        "superuser_access",
        "is_active",
    )

    search_fields = (
        "username",
        "work_email",
    )

    list_filter = (
        "role",
        "department",
        "is_locked",
        "is_active",
        "is_staff",
        "is_superuser",
    )

    readonly_fields = (
        "failed_login_attempts",
        "is_locked",
        "locked_at",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "HotelTech Assist",
            {
                "fields": (
                    "work_email",
                    "role",
                    "department",
                )
            },
        ),
        (
            "Account Security (Read Only)",
            {
                "fields": (
                    "failed_login_attempts",
                    "is_locked",
                    "locked_at",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "HotelTech Assist",
            {
                "fields": (
                    "email",
                    "work_email",
                    "role",
                    "department",
                )
            },
        ),
    )

    @admin.display(
        description="Django Admin Access",
        boolean=True,
    )
    def django_admin_access(self, obj):
        return obj.is_staff

    @admin.display(
        description="Superuser",
        boolean=True,
    )
    def superuser_access(self, obj):
        return obj.is_superuser


@admin.register(AccountSecurityEvent)
class AccountSecurityEventAdmin(admin.ModelAdmin):

    list_display = (
        "created_at",
        "event_type",
        "account",
        "username_attempted",
        "actor",
        "ip_address",
    )

    list_filter = (
        "event_type",
        "created_at",
    )

    search_fields = (
        "account__username",
        "username_attempted",
        "actor__username",
        "ip_address",
        "details",
    )

    date_hierarchy = "created_at"

    ordering = (
        "-created_at",
        "-id",
    )

    readonly_fields = (
        "account",
        "actor",
        "event_type",
        "username_attempted",
        "ip_address",
        "user_agent",
        "details",
        "created_at",
    )

    def has_module_permission(self, request):
        return (
            request.user.is_superuser
            or user_has_role(
                request.user,
                Roles.ADMINISTRATOR,
            )
        )

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
