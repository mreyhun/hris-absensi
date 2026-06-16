from django.contrib import admin

from .models import Attendance


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "tanggal", "jam_masuk", "jam_pulang", "status")
    list_filter = ("status", "tanggal")
    search_fields = ("employee__nama_lengkap", "employee__nik")
    autocomplete_fields = ("employee",)
    date_hierarchy = "tanggal"
