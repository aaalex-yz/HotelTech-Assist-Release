
from django.db.models import F


def apply_table_sorting(
    queryset,
    request,
    sort_options,
    *,
    sort_parameter="sort",
    direction_parameter="direction",
    default_sort=None,
    default_direction="asc",
    default_ordering="-pk",
    tie_breaker="pk",
    page_parameter="page",
    anchor=None,
):
    """
    Apply allowlisted sorting to a queryset and generate sort URLs.

    Clicking a new column starts with ascending order.
    Clicking the active column reverses its direction.
    """

    requested_sort = request.GET.get(sort_parameter)

    if requested_sort in sort_options:
        sort_by = requested_sort
    else:
        sort_by = (
            default_sort
            if default_sort in sort_options
            else None
        )

    direction = request.GET.get(
        direction_parameter,
        default_direction,
    ).lower()

    if direction not in ("asc", "desc"):
        direction = default_direction

    if sort_by:
        expression = sort_options[sort_by]

        if isinstance(expression, str):
            expression = F(expression)

        ordering = (
            expression.asc(nulls_last=True)
            if direction == "asc"
            else expression.desc(nulls_last=True)
        )

        queryset = queryset.order_by(
            ordering,
            F(tie_breaker).asc(nulls_last=True),
        )
    else:
        queryset = queryset.order_by(
            default_ordering,
            F(tie_breaker).asc(nulls_last=True),
        )

    sort_urls = {}

    for field in sort_options:
        if field == sort_by:
            next_direction = (
                "desc" if direction == "asc" else "asc"
            )
        else:
            next_direction = "asc"

        parameters = request.GET.copy()

        # Sorting a new column starts from the first page.
        parameters.pop(page_parameter, None)

        parameters[sort_parameter] = field
        parameters[direction_parameter] = next_direction

        url = f"?{parameters.urlencode()}"

        if anchor:
            url += f"#{anchor}"

        sort_urls[field] = url

    return queryset, {
        "sort_by": sort_by,
        "sort_direction": direction,
        "sort_urls": sort_urls,
    }


def get_pagination_urls(
    request,
    page,
    *,
    page_parameter="page",
    anchor=None,
):
    """Build pagination URLs while retaining active filters and sorting."""

    def build_url(page_number):
        parameters = request.GET.copy()
        parameters[page_parameter] = page_number

        url = f"?{parameters.urlencode()}"

        if anchor:
            url += f"#{anchor}"

        return url

    return {
        "previous_page_url": (
            build_url(page.previous_page_number())
            if page.has_previous()
            else None
        ),
        "next_page_url": (
            build_url(page.next_page_number())
            if page.has_next()
            else None
        ),
    }
