from datetime import timedelta

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from accounts.decorators import karyawan_required, manager_or_hr_required
from accounts.models import User
from attendance.models import Attendance

from .models import LeaveRequest, LeaveType


@karyawan_required
def ajukan_cuti(request):
    employee = request.user.employee

    if request.method == "POST":
        leave_type = get_object_or_404(LeaveType, pk=request.POST.get("leave_type"))
        LeaveRequest.objects.create(
            employee=employee,
            leave_type=leave_type,
            tanggal_mulai=parse_date(request.POST.get("tanggal_mulai")),
            tanggal_selesai=parse_date(request.POST.get("tanggal_selesai")),
            alasan=request.POST.get("alasan", ""),
            hr_cc_sent_at=timezone.now(),
        )
        manager_name = employee.manager.nama_lengkap if employee.manager else "Manager"
        messages.success(request, f"Pengajuan dikirim ke {manager_name} · HR ditembuskan")
        return redirect("karyawan_dashboard")

    context = {
        "employee": employee,
        "leave_types": LeaveType.objects.all(),
        "leave_balance": employee.leave_balances.filter(year=timezone.localdate().year).first(),
        "riwayat": employee.leave_requests.order_by("-created_at"),
    }
    return render(request, "leaves/cuti.html", context)


@manager_or_hr_required
def persetujuan_list(request):
    user = request.user
    status = request.GET.get("status", LeaveRequest.STATUS_PENDING)

    if user.role == User.ROLE_HR:
        base_qs = LeaveRequest.objects.all()
    else:
        base_qs = LeaveRequest.objects.filter(employee__manager=user.employee)

    counts = {
        "pending": base_qs.filter(status=LeaveRequest.STATUS_PENDING).count(),
        "approved": base_qs.filter(status=LeaveRequest.STATUS_APPROVED).count(),
        "rejected": base_qs.filter(status=LeaveRequest.STATUS_REJECTED).count(),
    }
    requests_qs = base_qs.filter(status=status).select_related("employee", "leave_type").order_by("-created_at")

    context = {"requests": requests_qs, "counts": counts, "active_status": status}
    return render(request, "leaves/persetujuan.html", context)


def _get_request_for_approver(user, pk):
    if user.role == User.ROLE_HR:
        return get_object_or_404(LeaveRequest, pk=pk)
    return get_object_or_404(LeaveRequest, pk=pk, employee__manager=user.employee)


@manager_or_hr_required
@require_POST
def approve_request(request, pk):
    leave_request = _get_request_for_approver(request.user, pk)

    now = timezone.now()
    leave_request.status = LeaveRequest.STATUS_APPROVED
    leave_request.approved_by = request.user
    leave_request.approved_at = now
    leave_request.hr_cc_sent_at = now
    leave_request.save()

    current = leave_request.tanggal_mulai
    while current <= leave_request.tanggal_selesai:
        if current.weekday() < 5:
            Attendance.objects.update_or_create(
                employee=leave_request.employee, tanggal=current,
                defaults={"status": Attendance.STATUS_CUTI, "jam_masuk": None, "jam_pulang": None},
            )
        current += timedelta(days=1)

    messages.success(
        request, f"Pengajuan {leave_request.employee.nama_lengkap} disetujui · Laporan terkirim ke HR"
    )
    return redirect("manager_persetujuan")


@manager_or_hr_required
@require_POST
def reject_request(request, pk):
    leave_request = _get_request_for_approver(request.user, pk)

    leave_request.status = LeaveRequest.STATUS_REJECTED
    leave_request.approved_by = request.user
    leave_request.approved_at = timezone.now()
    leave_request.save()

    messages.info(request, f"Pengajuan {leave_request.employee.nama_lengkap} ditolak")
    return redirect("manager_persetujuan")
