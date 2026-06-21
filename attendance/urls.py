from django.urls import path

from . import views

urlpatterns = [
    path("karyawan/checkin/", views.checkin, name="checkin"),
    path("karyawan/checkout/", views.checkout, name="checkout"),
    path("karyawan/rekap/", views.personal_rekap, name="karyawan_rekap"),
    path("karyawan/rekap/export/", views.rekap_export, name="rekap_export"),
]
