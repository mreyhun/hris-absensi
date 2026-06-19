from datetime import date, datetime, time, timedelta

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import karyawan_required

from .models import Attendance


@karyawan_required
@require_POST
def checkin(request):
    employee = request.user.employee
    today = timezone.localdate()
    now_time = timezone.localtime().time()

    attendance, created = Attendance.objects.get_or_create(
        employee=employee,
        tanggal=today,
        defaults={
            "jam_masuk": now_time,
            "status": Attendance.STATUS_TELAT if now_time > Attendance.LATE_THRESHOLD else Attendance.STATUS_HADIR,
        },
    )
    if not created:
        messages.warning(request, "Anda sudah check-in hari ini.")
    else:
        messages.success(request, f"Berhasil check-in pada {now_time.strftime('%H:%M')}")
    return redirect("karyawan_dashboard")


@karyawan_required
@require_POST
def checkout(request):
    employee = request.user.employee
    today = timezone.localdate()
    now_time = timezone.localtime().time()

    attendance = Attendance.objects.filter(employee=employee, tanggal=today).first()
    if not attendance or not attendance.jam_masuk:
        messages.error(request, "Anda belum check-in hari ini.")
    elif attendance.jam_pulang:
        messages.warning(request, "Anda sudah check-out hari ini.")
    else:
        attendance.jam_pulang = now_time
        attendance.save(update_fields=["jam_pulang"])
        messages.success(request, f"Berhasil check-out pada {now_time.strftime('%H:%M')}")
    return redirect("karyawan_dashboard")


@karyawan_required
def personal_rekap(request):
    employee = request.user.employee
    today = timezone.localdate()

    month_param = request.GET.get("month")
    year, month = today.year, today.month
    if month_param:
        try:
            year, month = (int(part) for part in month_param.split("-"))
        except (ValueError, TypeError):
            year, month = today.year, today.month

    records = Attendance.objects.filter(
        employee=employee, tanggal__year=year, tanggal__month=month
    ).order_by("tanggal")

    counts = {status: 0 for status, _ in Attendance.STATUS_CHOICES}
    for record in records:
        counts[record.status] = counts.get(record.status, 0) + 1

    total_minutes = 0
    overtime_minutes = 0
    late_minutes = 0
    early_leave_count = 0
    for record in records:
        if record.jam_masuk and record.jam_pulang:
            start = datetime.combine(record.tanggal, record.jam_masuk)
            end = datetime.combine(record.tanggal, record.jam_pulang)
            worked = (end - start).total_seconds() / 60
            total_minutes += worked
            if worked > 9 * 60:
                overtime_minutes += worked - 9 * 60
            if record.jam_pulang < time(17, 0):
                early_leave_count += 1
        if record.is_late and record.jam_masuk:
            masuk_minutes = record.jam_masuk.hour * 60 + record.jam_masuk.minute
            late_minutes += masuk_minutes - (8 * 60 + 15)

    first_of_month = date(year, month, 1)
    prev_month_date = first_of_month - timedelta(days=1)
    next_month_date = (first_of_month + timedelta(days=32)).replace(day=1)

    hadir_total = counts.get(Attendance.STATUS_HADIR, 0) + counts.get(Attendance.STATUS_TELAT, 0)
    total_days = records.count()
    attendance_rate = round((hadir_total / total_days) * 100) if total_days else 0

    total_h, total_m_rem = divmod(int(total_minutes), 60)
    overtime_h, overtime_m_rem = divmod(int(overtime_minutes), 60)

    context = {
        "employee": employee,
        "records": records,
        "counts": counts,
        "year": year,
        "month": month,
        "prev_month": f"{prev_month_date.year}-{prev_month_date.month:02d}",
        "next_month": f"{next_month_date.year}-{next_month_date.month:02d}",
        "total_minutes": int(total_minutes),
        "total_h": total_h,
        "total_m_rem": total_m_rem,
        "overtime_minutes": int(overtime_minutes),
        "overtime_h": overtime_h,
        "overtime_m_rem": overtime_m_rem,
        "late_minutes": int(late_minutes),
        "early_leave_count": early_leave_count,
        "attendance_rate": attendance_rate,
        "total_days": total_days,
        "hadir_total": counts.get("hadir", 0) + counts.get("telat", 0),
        "absent_total": counts.get("cuti", 0) + counts.get("izin", 0) + counts.get("sakit", 0) + counts.get("alpha", 0),
    }
    return render(request, "attendance/rekap.html", context)
