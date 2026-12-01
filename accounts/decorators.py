"""Access decorators shared by all application views."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from accounts.selectors import get_user_roles


def role_required(*roles):
    """Require an authenticated account with at least one explicitly supported role."""
    required = set(roles)

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_superuser and not (get_user_roles(request.user) & required):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator
