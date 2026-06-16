from django.contrib import admin

from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("nik", "nama_lengkap", "jabatan", "departemen", "manager", "status_karyawan", "is_active")
    list_filter = ("departemen", "status_karyawan", "is_active", "jenis_kelamin")
    search_fields = ("nik", "nama_lengkap", "jabatan", "user__email")
    autocomplete_fields = ("user", "manager", "departemen")
