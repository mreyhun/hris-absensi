from django.urls import path

from . import views

urlpatterns = [
    path("karyawan/dashboard/", views.karyawan_dashboard, name="karyawan_dashboard"),
    path("manager/dashboard/", views.manager_dashboard, name="manager_dashboard"),
    path("manager/tim/", views.manager_tim, name="manager_tim"),
    path("manager/rekap-tim/", views.manager_rekap_tim, name="manager_rekap_tim"),
    path("manager/rekap-tim/export/", views.manager_rekap_tim_export, name="manager_rekap_tim_export"),
    path("hr/dashboard/", views.hr_dashboard, name="hr_dashboard"),
    path("hr/karyawan/", views.hr_karyawan_list, name="hr_karyawan_list"),
    path("hr/laporan/", views.hr_laporan, name="hr_laporan"),
    path("hr/laporan/export/", views.hr_laporan_export, name="hr_laporan_export"),
]
