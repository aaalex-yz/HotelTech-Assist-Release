from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from inventory.models import Asset
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import Roles, role_required, user_has_role
from .forms import (
    ActivityForm,
    AssignTechnicianForm,
    StatusUpdateForm,
    SupportRequestForm,
)
from .models import RequestActivity, SupportRequest


TECHNICIAN_TRANSITIONS = {
    SupportRequest.Status.OPEN: (
        SupportRequest.Status.IN_PROGRESS,
        SupportRequest.Status.ON_HOLD,
    ),
    SupportRequest.Status.IN_PROGRESS: (
        SupportRequest.Status.ON_HOLD,
        SupportRequest.Status.RESOLVED,
    ),
    SupportRequest.Status.ON_HOLD: (
        SupportRequest.Status.IN_PROGRESS,
        SupportRequest.Status.RESOLVED,
    ),
    SupportRequest.Status.RESOLVED: (),
    SupportRequest.Status.CLOSED: (),
}


MANAGER_TRANSITIONS = {
    **TECHNICIAN_TRANSITIONS,
    SupportRequest.Status.RESOLVED: (
        SupportRequest.Status.IN_PROGRESS,
        SupportRequest.Status.CLOSED,
    ),
}


def permitted_status_transitions(user, current_status):
    if user_has_role(
        user,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    ):
        return MANAGER_TRANSITIONS.get(current_status, ())

    if user_has_role(user, Roles.TECHNICIAN):
        return TECHNICIAN_TRANSITIONS.get(current_status, ())

    return ()


def visible_requests(user):
    """Return support requests visible to the current user."""

    if user_has_role(
        user,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    ):
        return SupportRequest.objects.all()

    if user_has_role(user, Roles.TECHNICIAN):
        return SupportRequest.objects.filter(
            assigned_to=user
        )

    if user_has_role(user, Roles.STAFF):
        return SupportRequest.objects.filter(
            reporter=user
        )

    raise PermissionDenied(
        "Your account does not have an authorised role."
    )


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def management_dashboard(request):
    requests = SupportRequest.objects.all()
    assets = Asset.objects.all()

    active_statuses = (
        SupportRequest.Status.OPEN,
        SupportRequest.Status.IN_PROGRESS,
        SupportRequest.Status.ON_HOLD,
    )

    # Support request counts by priority.
    priority_totals = dict(
        requests.values("priority")
        .annotate(total=Count("id"))
        .values_list("priority", "total")
    )

    # Support request counts by status.
    status_totals = dict(
        requests.values("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )

    # Asset counts by operational status.
    asset_status_totals = dict(
        assets.values("asset_status")
        .annotate(total=Count("id"))
        .values_list("asset_status", "total")
    )

    total_requests = requests.count()
    total_assets = assets.count()

    priority_summary = [
        {
            "label": label,
            "total": priority_totals.get(value, 0),
            "percentage": (
                round(
                    priority_totals.get(value, 0)
                    / total_requests * 100
                )
                if total_requests
                else 0
            ),
        }
        for value, label in SupportRequest.Priority.choices
    ]

    status_summary = [
        {
            "label": label,
            "total": status_totals.get(value, 0),
            "percentage": (
                round(
                    status_totals.get(value, 0)
                    / total_requests * 100
                )
                if total_requests
                else 0
            ),
        }
        for value, label in SupportRequest.Status.choices
    ]

    asset_status_summary = [
        {
            "label": label,
            "total": asset_status_totals.get(value, 0),
            "percentage": (
                round(
                    asset_status_totals.get(value, 0)
                    / total_assets * 100
                )
                if total_assets
                else 0
            ),
        }
        for value, label in Asset.AssetStatus.choices
    ]

    active_requests = requests.filter(
        status__in=active_statuses
    )

    high_priority_active_requests = active_requests.filter(
        priority__in=(
            SupportRequest.Priority.HIGH,
            SupportRequest.Priority.CRITICAL,
        )
    ).count()

    unassigned_active_requests = active_requests.filter(
        assigned_to__isnull=True
    ).count()

    location_summary = (
        requests.values("location__location_code")
        .annotate(total=Count("id"))
        .order_by("-total", "location__location_code")[:5]
    )

    # Identify assets associated with repeated incidents.
    repeated_asset_incidents = (
        requests.filter(asset__isnull=False)
        .values(
            "asset_id",
            "asset__asset_tag",
            "asset__category__category_name",
        )
        .annotate(
            incident_count=Count("id"),
            active_incident_count=Count(
                "id",
                filter=Q(status__in=active_statuses),
            ),
        )
        .filter(incident_count__gte=2)
        .order_by("-incident_count", "asset__asset_tag")[:10]
    )

    recent_requests = (
        requests.select_related(
            "location",
            "asset",
            "assigned_to",
        )
        .order_by("-id")[:8]
    )

    recent_activity = (
        RequestActivity.objects.select_related(
            "request",
            "user",
        )
        .order_by("-recorded_at")[:8]
    )

    context = {
        "total_requests": total_requests,
        "open_requests": requests.filter(
            status=SupportRequest.Status.OPEN
        ).count(),
        "in_progress_requests": requests.filter(
            status=SupportRequest.Status.IN_PROGRESS
        ).count(),
        "on_hold_requests": requests.filter(
            status=SupportRequest.Status.ON_HOLD
        ).count(),
        "high_priority_active_requests": high_priority_active_requests,
        "unassigned_active_requests": unassigned_active_requests,
        "total_assets": total_assets,
        "active_assets": assets.filter(
            asset_status=Asset.AssetStatus.ACTIVE
        ).count(),
        "maintenance_assets": assets.filter(
            asset_status=Asset.AssetStatus.UNDER_MAINTENANCE
        ).count(),
        "priority_summary": priority_summary,
        "status_summary": status_summary,
        "asset_status_summary": asset_status_summary,
        "location_summary": location_summary,
        "repeated_asset_incidents": repeated_asset_incidents,
        "recent_requests": recent_requests,
        "recent_activity": recent_activity,
    }

    return render(
        request,
        "support/dashboard.html",
        context,
    )


@login_required
def request_list(request):
    requests = (
        visible_requests(request.user)
        .select_related(
            "reporter",
            "assigned_to",
            "location",
            "asset",
        )
        .order_by("-id")
    )

    return render(
        request,
        "support/request_list.html",
        {"requests": requests},
    )


@login_required
def create_request(request):
    if request.method == "POST":
        form = SupportRequestForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                support_request = form.save(commit=False)
                support_request.reporter = request.user
                support_request.save()

                RequestActivity.objects.create(
                    request=support_request,
                    user=request.user,
                    activity_type="CREATED",
                    details="Support request submitted.",
                )

            messages.success(
                request,
                "Your support request has been submitted.",
            )

            return redirect(
                "support:request_detail",
                pk=support_request.pk,
            )

    else:
        form = SupportRequestForm()

    return render(
        request,
        "support/request_form.html",
        {"form": form},
    )


@login_required
def request_detail(request, pk):
    support_request = get_object_or_404(
        visible_requests(request.user).select_related(
            "reporter",
            "assigned_to",
            "location",
            "asset",
        ),
        pk=pk,
    )

    activities = support_request.activities.select_related(
        "user"
    )

    activity_form = ActivityForm()

    return render(
        request,
        "support/request_detail.html",
        {
            "support_request": support_request,
            "activities": activities,
            "activity_form": activity_form,
        },
    )


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def assign_technician(request, pk):
    support_request = get_object_or_404(
        SupportRequest,
        pk=pk,
    )

    if request.method == "POST":
        form = AssignTechnicianForm(request.POST)

        if form.is_valid():
            technician = form.cleaned_data["technician"]

            with transaction.atomic():
                support_request.assigned_to = technician
                support_request.save(
                    update_fields=["assigned_to"]
                )

                RequestActivity.objects.create(
                    request=support_request,
                    user=request.user,
                    activity_type="ASSIGNED",
                    details=(
                        f"Assigned to {technician.username}."
                        if technician
                        else "Technician assignment removed."
                    ),
                )

            messages.success(
                request,
                "Technician assignment updated.",
            )

            return redirect(
                "support:request_detail",
                pk=pk,
            )

    else:
        form = AssignTechnicianForm(
            initial={"technician": support_request.assigned_to}
        )

    return render(
        request,
        "support/assign_technician.html",
        {
            "form": form,
            "support_request": support_request,
        },
    )


@login_required
def update_request_status(request, pk):
    support_request = get_object_or_404(
        visible_requests(request.user),
        pk=pk,
    )

    if not user_has_role(
        request.user,
        Roles.TECHNICIAN,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    ):
        raise PermissionDenied(
            "You cannot update this request."
        )

    allowed_statuses = permitted_status_transitions(
        request.user,
        support_request.status,
    )

    if not allowed_statuses:
        messages.info(
            request,
            "No further status transitions are available."
        )
        return redirect(
            "support:request_detail",
            pk=pk,
        )

    if request.method == "POST":
        form = StatusUpdateForm(
            request.POST,
            allowed_statuses=allowed_statuses,
        )

        if form.is_valid():
            new_status = form.cleaned_data["status"]
            details = form.cleaned_data["details"]

            with transaction.atomic():
                locked_request = (
                    SupportRequest.objects
                    .select_for_update()
                    .get(pk=pk)
                )

                # Recheck technician assignment in case it changed
                # after the request was initially retrieved.
                if (
                    user_has_role(request.user, Roles.TECHNICIAN)
                    and locked_request.assigned_to_id != request.user.pk
                ):
                    raise PermissionDenied(
                        "This request is no longer assigned to you."
                    )

                current_status = locked_request.status

                current_allowed = permitted_status_transitions(
                    request.user,
                    current_status,
                )

                # Revalidate against the latest database state.
                if new_status not in current_allowed:
                    messages.error(
                        request,
                        "This status transition is no longer permitted."
                    )
                    return redirect(
                        "support:request_detail",
                        pk=pk,
                    )

                locked_request.status = new_status
                locked_request.save(
                    update_fields=["status"]
                )

                RequestActivity.objects.create(
                    request=locked_request,
                    user=request.user,
                    activity_type="STATUS_UPDATED",
                    details=(
                        f"Status changed from {current_status} "
                        f"to {new_status}. Notes: {details}"
                    ),
                )

            messages.success(
                request,
                "Request status updated successfully.",
            )

            return redirect(
                "support:request_detail",
                pk=pk,
            )

    else:
        form = StatusUpdateForm(
            initial={"status": allowed_statuses[0]},
            allowed_statuses=allowed_statuses,
        )

    return render(
        request,
        "support/update_status.html",
        {
            "form": form,
            "support_request": support_request,
        },
    )


@login_required
def add_activity(request, pk):
    support_request = get_object_or_404(
        visible_requests(request.user),
        pk=pk,
    )

    if not user_has_role(
        request.user,
        Roles.TECHNICIAN,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    ):
        raise PermissionDenied(
            "You cannot add activity to this request."
        )

    if request.method == "POST":
        form = ActivityForm(request.POST)

        if form.is_valid():
            activity = form.save(commit=False)
            activity.request = support_request
            activity.user = request.user
            activity.activity_type = "NOTE"
            activity.save()

            messages.success(
                request,
                "Activity recorded successfully.",
            )

    return redirect(
        "support:request_detail",
        pk=pk,
    )