from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render


class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


@login_required(login_url="login")
def akun_view(request):
    employee = request.user.employee
    return render(request, "accounts/akun.html", {"employee": employee})
