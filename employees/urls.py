from django.urls import path

from . import views

urlpatterns = [
    path("karyawan/dashboard/", views.karyawan_dashboard, name="karyawan_dashboard"),
    path("manager/dashboard/", views.manager_dashboard, name="manager_dashboard"),
    path("hr/dashboard/", views.hr_dashboard, name="hr_dashboard"),
    path("hr/karyawan/", views.hr_karyawan_list, name="hr_karyawan_list"),
]
