from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import CustomLoginView, akun_view

urlpatterns = [
    path("login/", CustomLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("akun/", akun_view, name="akun"),
]
