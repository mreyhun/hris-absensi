from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from accounts.models import User


@login_required
def beranda(request):
    role = request.user.role
    if role == User.ROLE_KARYAWAN:
        return redirect("karyawan_dashboard")
    if role == User.ROLE_MANAGER:
        return redirect("manager_dashboard")
    if role == User.ROLE_HR:
        return redirect("hr_dashboard")
    return redirect("login")
