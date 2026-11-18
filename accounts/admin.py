
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Department, Role, User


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
        "is_staff",
        "is_active",
    )

    search_fields = (
        "username",
        "work_email",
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
