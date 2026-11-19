from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from accounts.permissions import (
    Roles,
    role_required,
    user_has_role,
)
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

    assets = (
        Asset.objects
        .select_related("category", "location")
        .order_by("asset_tag")
    )

    if search_query:
        assets = assets.filter(
            Q(asset_tag__icontains=search_query)
            | Q(category__category_name__icontains=search_query)
            | Q(location__location_code__icontains=search_query)
        )

    return render(
        request,
        "inventory/asset_list.html",
        {
            "assets": assets,
            "search_query": search_query,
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

    related_requests = (
        related_requests
        .select_related("reporter", "assigned_to")
        .order_by("-id")
    )

    return render(
        request,
        "inventory/asset_detail.html",
        {
            "asset": asset,
            "related_requests": related_requests,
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
