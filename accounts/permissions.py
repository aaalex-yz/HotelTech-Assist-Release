
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


class Roles:
    STAFF = "Staff"
    TECHNICIAN = "Technician"
    MANAGER = "Manager"
    ADMINISTRATOR = "Administrator"


def user_has_role(user, *allowed_roles):
    """
    Check whether an authenticated user has one
    of the specified organisational roles.
    """

    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return (
        user.role is not None
        and user.role.role_name in allowed_roles
    )


def role_required(*allowed_roles):
    """
    Restrict a view to authenticated users
    with one of the specified organisational roles.
    """

    if not allowed_roles:
        raise ValueError("At least one role must be specified.")

    def decorator(view_func):

        @wraps(view_func)
        @login_required
        def wrapped_view(request, *args, **kwargs):

            if not user_has_role(
                request.user,
                *allowed_roles,
            ):
                raise PermissionDenied(
                    "You do not have permission to access this resource."
                )

            return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator
