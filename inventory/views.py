from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import (
    Roles,
    role_required,
    user_has_role,
)
from config.table_sorting import (
    apply_table_sorting,
    get_pagination_urls,
)
from support.models import SupportRequest

from .forms import AssetForm
from .models import Asset


@role_required(
    Roles.STAFF,
    Roles.TECHNICIAN,
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def asset_list(request):
    search_query = request.GET.get("q", "").strip()

    asset_counts = Asset.objects.aggregate(
        total_registered_assets=Count("pk"),
        active_assets=Count(
            "pk",
            filter=Q(asset_status=Asset.AssetStatus.ACTIVE),
        ),
        under_maintenance_assets=Count(
            "pk",
            filter=Q(
                asset_status=Asset.AssetStatus.UNDER_MAINTENANCE
            ),
        ),
        inactive_assets=Count(
            "pk",
            filter=Q(asset_status=Asset.AssetStatus.INACTIVE),
        ),
        retired_assets=Count(
            "pk",
            filter=Q(asset_status=Asset.AssetStatus.RETIRED),
        ),
    )

    assets = (
        Asset.objects
        .select_related("category", "location")
    )

    if search_query:
        assets = assets.filter(
            Q(asset_tag__icontains=search_query)
            | Q(category__category_name__icontains=search_query)
            | Q(location__location_code__icontains=search_query)
        )

    asset_status_order = Case(
        When(asset_status=Asset.AssetStatus.ACTIVE, then=Value(1)),
        When(
            asset_status=Asset.AssetStatus.UNDER_MAINTENANCE,
            then=Value(2),
        ),
        When(asset_status=Asset.AssetStatus.INACTIVE, then=Value(3)),
        When(asset_status=Asset.AssetStatus.RETIRED, then=Value(4)),
        output_field=IntegerField(),
    )

    sort_options = {
        "asset_tag": "asset_tag",
        "category": "category__category_name",
        "location": "location__location_code",
        "status": asset_status_order,
    }

    assets, sorting_context = apply_table_sorting(
        assets,
        request,
        sort_options,
        default_sort="asset_tag",
        default_direction="asc",
        tie_breaker="asset_tag",
        page_parameter="page",
        anchor="asset-results",
    )

    assets = Paginator(
        assets,
        20,
    ).get_page(request.GET.get("page"))

    pagination_context = get_pagination_urls(
        request,
        assets,
        page_parameter="page",
        anchor="asset-results",
    )

    return render(
        request,
        "inventory/asset_list.html",
        {
            "assets": assets,
            "search_query": search_query,
            **asset_counts,
            **sorting_context,
            **pagination_context,
        },
    )


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def asset_create(request):
    if request.method == "POST":
        form = AssetForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    asset = form.save()

            except IntegrityError:
                form.add_error(
                    "asset_tag",
                    "This asset tag is already registered.",
                )

            else:
                messages.success(
                    request,
                    f"Asset {asset.asset_tag} registered successfully.",
                )
                return redirect("inventory:asset_list")

    else:
        form = AssetForm()

    return render(
        request,
        "inventory/asset_form.html",
        {"form": form},
    )


@role_required(
    Roles.STAFF,
    Roles.TECHNICIAN,
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def asset_detail(request, pk):
    asset = get_object_or_404(
        Asset.objects.select_related("category", "location"),
        pk=pk,
    )

    related_requests = asset.support_requests.all()

    # Preserve role-based visibility of asset request history.
    if not user_has_role(
        request.user,
        Roles.MANAGER,
        Roles.ADMINISTRATOR,
    ):
        if user_has_role(request.user, Roles.TECHNICIAN):
            related_requests = related_requests.filter(
                assigned_to=request.user
            )
        else:
            related_requests = related_requests.filter(
                reporter=request.user
            )

    related_requests = related_requests.select_related(
        "reporter",
        "assigned_to",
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

    history_sort_options = {
        "request": "created_at",
        "priority": priority_order,
        "status": status_order,
        "reporter": "reporter__username",
        "technician": "assigned_to__username",
    }

    related_requests, history_sorting = apply_table_sorting(
        related_requests,
        request,
        history_sort_options,
        sort_parameter="history_sort",
        direction_parameter="history_direction",
        default_ordering=F("created_at").desc(nulls_last=True),
        tie_breaker="id",
        anchor="support-request-history",
    )

    related_requests = Paginator(
        related_requests,
        10,
    ).get_page(request.GET.get("history_page"))
    history_pagination = get_pagination_urls(
        request,
        related_requests,
        page_parameter="history_page",
        anchor="support-request-history",
    )

    return render(
        request,
        "inventory/asset_detail.html",
        {
            "asset": asset,
            "related_requests": related_requests,
            "history_sorting": history_sorting,
            **history_pagination,
        },
    )


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def asset_update(request, pk):
    asset = get_object_or_404(Asset, pk=pk)

    if request.method == "POST":
        form = AssetForm(request.POST, instance=asset)

        if form.is_valid():
            try:
                with transaction.atomic():
                    asset = form.save()

            except IntegrityError:
                form.add_error(
                    "asset_tag",
                    "This asset tag is already registered.",
                )

            else:
                messages.success(
                    request,
                    f"Asset {asset.asset_tag} updated successfully.",
                )
                return redirect(
                    "inventory:asset_detail",
                    pk=asset.pk,
                )

    else:
        form = AssetForm(instance=asset)

    return render(
        request,
        "inventory/asset_form.html",
        {
            "form": form,
            "asset": asset,
        },
    )