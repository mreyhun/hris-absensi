from django.urls import path

from . import views

urlpatterns = [
    path("karyawan/cuti/", views.ajukan_cuti, name="karyawan_cuti"),
    path("manager/persetujuan/", views.persetujuan_list, name="manager_persetujuan"),
    path("manager/persetujuan/<int:pk>/approve/", views.approve_request, name="approve_leave_request"),
    path("manager/persetujuan/<int:pk>/reject/", views.reject_request, name="reject_leave_request"),
]
