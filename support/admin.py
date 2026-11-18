from django.contrib import admin

from .models import RequestActivity, SupportRequest


class RequestActivityInline(admin.TabularInline):
    model = RequestActivity
    extra = 0
    readonly_fields = ("recorded_at",)


@admin.register(SupportRequest)
class SupportRequestAdmin(admin.ModelAdmin):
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
    inlines = [RequestActivityInline]


@admin.register(RequestActivity)
class RequestActivityAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "user", "activity_type", "recorded_at")
    list_filter = ("activity_type",)
    readonly_fields = ("recorded_at",)
