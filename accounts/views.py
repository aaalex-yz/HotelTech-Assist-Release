from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import Roles, role_required
from .forms import SecureAuthenticationForm
from .models import AccountSecurityEvent, User
from .security_forms import (
    SecurityEventFilterForm,
    UnlockAccountForm,
)


class SecureLoginView(LoginView):
    authentication_form = SecureAuthenticationForm
    template_name = "registration/login.html"
    redirect_authenticated_user = True


def can_unlock_account(actor, target):
    """
    Determine whether an actor can unlock a target account.

    Superusers and organisational Administrators can unlock any account.
    Managers can unlock Staff and Technician accounts only.
    """

    if actor.is_superuser:
        return True

    actor_role = (
        actor.role.role_name
        if actor.role
        else None
    )

    target_role = (
        target.role.role_name
        if target.role
        else None
    )

    if actor_role == Roles.ADMINISTRATOR:
        return True

    if actor_role == Roles.MANAGER:
        return target_role in (
            Roles.STAFF,
            Roles.TECHNICIAN,
        )

    return False


def get_request_ip(request):
    """Return the validated client IP using trusted proxy configuration."""

    from accounts.client_ip import get_client_ip

    return get_client_ip(request.META)


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
def security_dashboard(request):
    """
    Display account security information for Managers and Administrators.

    Includes locked accounts, daily security event totals, and a
    filterable, paginated history of account security events.
    Unlock permissions are evaluated separately for each account.
    """
    today = timezone.localdate()

    all_events = AccountSecurityEvent.objects.select_related(
        "account",
        "actor",
    )

    locked_accounts = list(
        User.objects.filter(
            is_locked=True,
        )
        .select_related(
            "role",
            "department",
        )
        .order_by("locked_at", "username")
    )

    # Attach the actor's actual unlock permission to each row.
    for account in locked_accounts:
        account.can_unlock = can_unlock_account(
            request.user,
            account,
        )

    failed_event_types = (
        AccountSecurityEvent.EventType.LOGIN_FAILED,
        AccountSecurityEvent.EventType.LOGIN_BLOCKED,
        AccountSecurityEvent.EventType.LOGIN_THROTTLED,
    )

    failed_attempts_today = all_events.filter(
        event_type__in=failed_event_types,
        created_at__date=today,
    ).count()

    security_events_today = all_events.filter(
        created_at__date=today,
    ).count()

    # Security event filtering.
    filter_form = SecurityEventFilterForm(
        request.GET if request.GET else None,
    )

    filtered_events = all_events

    if filter_form.is_bound and filter_form.is_valid():
        event_type = filter_form.cleaned_data.get("event_type")
        username = filter_form.cleaned_data.get("username")
        date_from = filter_form.cleaned_data.get("date_from")
        date_to = filter_form.cleaned_data.get("date_to")

        if event_type:
            filtered_events = filtered_events.filter(
                event_type=event_type,
            )

        if username:
            filtered_events = filtered_events.filter(
                Q(account__username__icontains=username)
                | Q(username_attempted__icontains=username)
                | Q(actor__username__icontains=username)
            )

        if date_from:
            filtered_events = filtered_events.filter(
                created_at__date__gte=date_from,
            )

        if date_to:
            filtered_events = filtered_events.filter(
                created_at__date__lte=date_to,
            )

    event_page = Paginator(
        filtered_events,
        15,
    ).get_page(request.GET.get("page"))

    def page_url(page_number):
        parameters = request.GET.copy()
        parameters["page"] = page_number

        return (
            f"?{parameters.urlencode()}"
            "#security-events"
        )

    pagination = {
        "previous_url": (
            page_url(event_page.previous_page_number())
            if event_page.has_previous()
            else None
        ),
        "next_url": (
            page_url(event_page.next_page_number())
            if event_page.has_next()
            else None
        ),
    }

    context = {
        "locked_accounts": locked_accounts,
        "locked_account_count": len(locked_accounts),
        "failed_attempts_today": failed_attempts_today,
        "security_events_today": security_events_today,
        "filter_form": filter_form,
        "events": event_page,
        "pagination": pagination,
        "unlock_form": UnlockAccountForm(),
    }

    return render(
        request,
        "accounts/security_dashboard.html",
        context,
    )


@role_required(
    Roles.MANAGER,
    Roles.ADMINISTRATOR,
)
@require_POST
def unlock_account(request, user_id):
    target = get_object_or_404(
        User.objects.select_related("role"),
        pk=user_id,
    )

    if not can_unlock_account(request.user, target):
        raise PermissionDenied(
            "You are not authorised to unlock this account."
        )

    form = UnlockAccountForm(request.POST)

    if not form.is_valid():
        messages.error(
            request,
            "Please provide a reason of at least 10 characters.",
        )
        return redirect("security_dashboard")

    with transaction.atomic():

        target = (
            User.objects
            .select_related("role")
            .select_for_update(of=("self",))
            .get(pk=user_id)
        )

        # Recheck permission while processing the operation.
        if not can_unlock_account(request.user, target):
            raise PermissionDenied(
                "You are not authorised to unlock this account."
            )

        if not target.is_locked:
            messages.info(
                request,
                "This account is not currently locked.",
            )
            return redirect("security_dashboard")

        if not target.is_active:
            messages.error(
                request,
                (
                    "This account is inactive for a separate reason. "
                    "An Administrator must review its active status."
                ),
            )
            return redirect("security_dashboard")

        reason = form.cleaned_data["reason"]

        target.is_locked = False
        target.failed_login_attempts = 0
        target.locked_at = None

        target.save(
            update_fields=[
                "is_locked",
                "failed_login_attempts",
                "locked_at",
            ],
        )

        AccountSecurityEvent.objects.create(
            account=target,
            actor=request.user,
            event_type=(
                AccountSecurityEvent.EventType.ACCOUNT_UNLOCKED
            ),
            username_attempted=target.username,
            ip_address=get_request_ip(request),
            user_agent=request.META.get(
                "HTTP_USER_AGENT",
                "",
            )[:512],
            details=f"Reason: {reason}",
        )

    messages.success(
        request,
        f"Account '{target.username}' has been unlocked.",
    )

    return redirect("security_dashboard")
