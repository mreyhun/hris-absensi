from functools import wraps

from django.shortcuts import redirect

from .models import User


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated or request.user.role not in roles:
                return redirect("beranda")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


karyawan_required = role_required(User.ROLE_KARYAWAN)
manager_required = role_required(User.ROLE_MANAGER)
hr_required = role_required(User.ROLE_HR)
manager_or_hr_required = role_required(User.ROLE_MANAGER, User.ROLE_HR)
