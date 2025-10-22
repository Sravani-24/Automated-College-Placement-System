from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def require_groups(*group_names):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            user_groups = set(request.user.groups.values_list("name", flat=True))
            if any(group in user_groups for group in group_names):
                return view_func(request, *args, **kwargs)
            raise PermissionDenied
        return _wrapped
    return decorator









