from django.contrib import admin

from .models import RequestActivity, SupportRequest


class RequestActivityInline(admin.TabularInline):
    """Display request history without permitting direct modification."""

    model = RequestActivity
    extra = 0
    can_delete = False
    readonly_fields = tuple(
        field.name for field in RequestActivity._meta.fields
    )

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SupportRequest)
class SupportRequestAdmin(admin.ModelAdmin):
    """Provide read-only administrative access to support requests."""

    list_display = (
        "id",
        "reporter",
        "assigned_to",
        "location",
        "priority",
        "status",
    )
    list_filter = ("priority", "status", "location")
    search_fields = ("description",)

    readonly_fields = tuple(
        field.name for field in SupportRequest._meta.fields
    )

    inlines = [RequestActivityInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RequestActivity)
class RequestActivityAdmin(admin.ModelAdmin):
    """Expose activity history for inspection, not modification."""

    list_display = (
        "id",
        "request",
        "user",
        "activity_type",
        "recorded_at",
    )
    list_filter = ("activity_type",)
    readonly_fields = tuple(
        field.name for field in RequestActivity._meta.fields
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
