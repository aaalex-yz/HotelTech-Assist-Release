from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import (
    Case,
    Count,
    F,
    IntegerField,
    Q,
    Subquery,
    Value,
    When,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from accounts.permissions import Roles, role_required, user_has_role
from config.table_sorting import (
    apply_table_sorting,
    get_pagination_urls,
)
from inventory.models import Asset
from .forms import (
    ActivityForm,
    AssignTechnicianForm,
    PriorityUpdateForm,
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
    """
    Return the status transitions permitted for the user's role.

    Managers and Administrators can reopen resolved requests and close
    them. Technicians can perform the transitions defined in
    TECHNICIAN_TRANSITIONS. Other roles cannot change request status.
    """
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
    """
    Return the support requests accessible to the user's organisational role.

    Managers and Administrators can view all requests. Technicians can view
    requests assigned to them, while Staff can view requests they reported.
    Users without an authorised role are denied access.
    """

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

    priority_order = Case(
        When(priority=SupportRequest.Priority.LOW, then=Value(1)),
        When(priority=SupportRequest.Priority.MEDIUM, then=Value(2)),
        When(priority=SupportRequest.Priority.HIGH, then=Value(3)),
        When(priority=SupportRequest.Priority.CRITICAL, then=Value(4)),
        output_field=IntegerField(),
    )

    status_order = Case(
        When(status=SupportRequest.Status.OPEN, then=Value(1)),
        When(status=SupportRequest.Status.IN_PROGRESS, then=Value(2)),
        When(status=SupportRequest.Status.ON_HOLD, then=Value(3)),
        When(status=SupportRequest.Status.RESOLVED, then=Value(4)),
        When(status=SupportRequest.Status.CLOSED, then=Value(5)),
        output_field=IntegerField(),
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

    # ---------------------------------------------------------
    # Repeated incidents by asset
    # ---------------------------------------------------------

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
    )

    repeated_asset_options = {
        "asset_tag": "asset__asset_tag",
        "category": "asset__category__category_name",
        "total": "incident_count",
        "active": "active_incident_count",
    }

    repeated_asset_incidents, repeated_sorting = (
        apply_table_sorting(
            repeated_asset_incidents,
            request,
            repeated_asset_options,
            sort_parameter="ri_sort",
            direction_parameter="ri_direction",
            default_sort="total",
            default_direction="desc",
            tie_breaker="asset_id",
            page_parameter="incidents_page",
            anchor="repeated-incidents",
        )
    )

    repeated_asset_incidents = Paginator(
        repeated_asset_incidents,
        10,
    ).get_page(request.GET.get("incidents_page"))

    repeated_pagination = get_pagination_urls(
        request,
        repeated_asset_incidents,
        page_parameter="incidents_page",
        anchor="repeated-incidents",
    )

    # ---------------------------------------------------------
    # Recent support requests: retain the latest eight records
    # ---------------------------------------------------------

    recent_request_ids = (
        requests.order_by(F("created_at").desc(nulls_last=True), "-id")
        .values("pk")[:8]
    )

    recent_requests = (
        requests.filter(
            pk__in=Subquery(recent_request_ids)
        )
        .select_related(
            "location",
            "asset",
            "assigned_to",
            "reporter",
        )
    )

    recent_request_options = {
        "request": "created_at",
        "location": "location__location_code",
        "asset": "asset__asset_tag",
        "priority": priority_order,
        "status": status_order,
        "technician": "assigned_to__username",
        "reporter": "reporter__username",
    }

    recent_requests, recent_request_sorting = (
        apply_table_sorting(
            recent_requests,
            request,
            recent_request_options,
            sort_parameter="rr_sort",
            direction_parameter="rr_direction",
            default_ordering=F("created_at").desc(nulls_last=True),
            tie_breaker="id",
            page_parameter="rr_page",
            anchor="recent-requests",
        )
    )

    # ---------------------------------------------------------
    # Recent activity: retain the latest eight activity records
    # ---------------------------------------------------------

    recent_activity_ids = (
        RequestActivity.objects
        .order_by("-recorded_at", "-id")
        .values("pk")[:8]
    )

    recent_activity = (
        RequestActivity.objects
        .filter(pk__in=Subquery(recent_activity_ids))
        .select_related(
            "request",
            "user",
        )
    )

    recent_activity_options = {
        "date": "recorded_at",
        "request": "request_id",
        "activity": "activity_type",
        "user": "user__username",
    }

    recent_activity, recent_activity_sorting = (
        apply_table_sorting(
            recent_activity,
            request,
            recent_activity_options,
            sort_parameter="ra_sort",
            direction_parameter="ra_direction",
            default_sort="date",
            default_direction="desc",
            tie_breaker="id",
            page_parameter="ra_page",
            anchor="recent-activity",
        )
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
        "repeated_sorting": repeated_sorting,
        "repeated_pagination": repeated_pagination,
        "recent_requests": recent_requests,
        "recent_request_sorting": recent_request_sorting,
        "recent_activity": recent_activity,
        "recent_activity_sorting": recent_activity_sorting,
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
    )

    priority_order = Case(
        When(priority=SupportRequest.Priority.LOW, then=Value(1)),
        When(priority=SupportRequest.Priority.MEDIUM, then=Value(2)),
        When(priority=SupportRequest.Priority.HIGH, then=Value(3)),
        When(priority=SupportRequest.Priority.CRITICAL, then=Value(4)),
        output_field=IntegerField(),
    )

    status_order = Case(
        When(status=SupportRequest.Status.OPEN, then=Value(1)),
        When(status=SupportRequest.Status.IN_PROGRESS, then=Value(2)),
        When(status=SupportRequest.Status.ON_HOLD, then=Value(3)),
        When(status=SupportRequest.Status.RESOLVED, then=Value(4)),
        When(status=SupportRequest.Status.CLOSED, then=Value(5)),
        output_field=IntegerField(),
    )

    sort_options = {
        "request": "created_at",
        "location": "location__location_code",
        "asset": "asset__asset_tag",
        "priority": priority_order,
        "status": status_order,
        "technician": "assigned_to__username",
        "reporter": "reporter__username",
    }

    requests, sorting_context = apply_table_sorting(
        requests,
        request,
        sort_options,
        default_ordering=F("created_at").desc(nulls_last=True),
        tie_breaker="id",
        page_parameter="page",
        anchor="support-request-results",
    )

    requests = Paginator(
        requests,
        20,
    ).get_page(request.GET.get("page"))

    pagination_context = get_pagination_urls(
        request,
        requests,
        page_parameter="page",
        anchor="support-request-results",
    )

    return render(
        request,
        "support/request_list.html",
        {
            "requests": requests,
            **sorting_context,
            **pagination_context,
        },
    )


@role_required(
    Roles.STAFF,
    Roles.TECHNICIAN,
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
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

    assets_by_location = defaultdict(list)
    for asset in Asset.objects.filter(
        asset_status=Asset.AssetStatus.ACTIVE
    ).order_by("asset_tag"):
        if asset.location_id:
            assets_by_location[str(asset.location_id)].append(
                {
                    "id": str(asset.pk),
                    "label": str(asset),
                }
            )

    return render(
        request,
        "support/request_form.html",
        {
            "form": form,
            "assets_by_location": dict(assets_by_location),
        },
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

    activities = (
        support_request.activities
        .select_related("user")
        .order_by("-recorded_at", "-id")
    )

    activity_form = ActivityForm()

    can_manage_requests = user_has_role(
        request.user,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    )
    can_add_activity = user_has_role(
        request.user,
        Roles.TECHNICIAN,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    )
    can_update_priority = (
        can_add_activity
        and support_request.status != SupportRequest.Status.CLOSED
    )
    can_update_status = bool(
        permitted_status_transitions(
            request.user,
            support_request.status,
        )
    )

    return render(
        request,
        "support/request_detail.html",
        {
            "support_request": support_request,
            "activities": activities,
            "activity_form": activity_form,
            "can_manage_requests": can_manage_requests,
            "can_update_priority": can_update_priority,
            "can_update_status": can_update_status,
            "can_add_activity": can_add_activity,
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
                locked_request = get_object_or_404(
                    SupportRequest.objects.select_for_update(),
                    pk=pk,
                )

                # Revalidate the selected technician against current data.
                if technician is not None:
                    technician_is_valid = (
                        User.objects.filter(
                            pk=technician.pk,
                            role__role_name=Roles.TECHNICIAN,
                            is_active=True,
                        ).exists()
                    )

                    if not technician_is_valid:
                        form.add_error(
                            "technician",
                            "The selected technician is no longer active "
                            "or authorised.",
                        )
                        return render(
                            request,
                            "support/assign_technician.html",
                            {
                                "form": form,
                                "support_request": locked_request,
                            },
                        )

                previous_technician_id = locked_request.assigned_to_id
                new_technician_id = (
                    technician.pk if technician else None
                )

                # Do not create activity for an unchanged assignment.
                if previous_technician_id == new_technician_id:
                    messages.info(
                        request,
                        "The selected technician is already assigned.",
                    )
                    return redirect(
                        "support:request_detail",
                        pk=pk,
                    )

                locked_request.assigned_to = technician
                locked_request.save(
                    update_fields=["assigned_to"]
                )

                RequestActivity.objects.create(
                    request=locked_request,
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
def update_request_priority(request, pk):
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
            "You cannot update this request's priority."
        )

    if support_request.status == SupportRequest.Status.CLOSED:
        messages.error(
            request,
            "Priority cannot be changed for a closed request.",
        )

        return redirect(
            "support:request_detail",
            pk=pk,
        )

    if request.method == "POST":
        form = PriorityUpdateForm(request.POST)

        if form.is_valid():
            new_priority = form.cleaned_data["priority"]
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

                # Recheck the latest request status.
                if locked_request.status == SupportRequest.Status.CLOSED:
                    messages.error(
                        request,
                        "Priority cannot be changed for a closed request.",
                    )

                    return redirect(
                        "support:request_detail",
                        pk=pk,
                    )

                previous_priority = locked_request.priority

                # Avoid creating unnecessary activity records.
                if new_priority == previous_priority:
                    messages.info(
                        request,
                        "The selected priority is already assigned.",
                    )

                    return redirect(
                        "support:request_detail",
                        pk=pk,
                    )

                previous_priority_display = (
                    locked_request.get_priority_display()
                )

                locked_request.priority = new_priority

                new_priority_display = (
                    locked_request.get_priority_display()
                )

                locked_request.save(
                    update_fields=["priority"]
                )

                RequestActivity.objects.create(
                    request=locked_request,
                    user=request.user,
                    activity_type="PRIORITY_UPDATED",
                    details=(
                        f"Priority changed from "
                        f"{previous_priority_display} "
                        f"to {new_priority_display}. "
                        f"Reason: {details}"
                    ),
                )

            messages.success(
                request,
                "Request priority updated successfully.",
            )

            return redirect(
                "support:request_detail",
                pk=pk,
            )

    else:
        form = PriorityUpdateForm(
            initial={
                "priority": support_request.priority,
            }
        )

    return render(
        request,
        "support/update_priority.html",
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
@require_POST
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
    else:
        messages.error(
            request,
            "Activity could not be recorded. Please check the "
            "submitted information and try again.",
        )

    return redirect(
        "support:request_detail",
        pk=pk,
    )