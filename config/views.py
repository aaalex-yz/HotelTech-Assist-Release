from django.shortcuts import redirect


def home(request):
    """Redirect visitors to the appropriate application landing page."""

    if request.user.is_authenticated:
        return redirect("support:request_list")

    return redirect("login")
