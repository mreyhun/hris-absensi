from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def beranda(request):
    employee = getattr(request.user, "employee", None)
    return render(request, "core/beranda.html", {"employee": employee})
