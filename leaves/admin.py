from django.contrib import admin

from .models import LeaveBalance, LeaveRequest, LeaveType


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ("nama", "requires_attachment", "default_quota")
    search_fields = ("nama",)


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "year", "total_days", "used_days", "sisa")
    list_filter = ("year",)
    search_fields = ("employee__nama_lengkap", "employee__nik")
    autocomplete_fields = ("employee",)


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "tanggal_mulai", "tanggal_selesai", "status", "approved_by")
    list_filter = ("status", "leave_type")
    search_fields = ("employee__nama_lengkap", "employee__nik", "alasan")
    autocomplete_fields = ("employee", "leave_type")
    date_hierarchy = "tanggal_mulai"
