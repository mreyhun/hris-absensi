from django.shortcuts import render
from django.utils import timezone

from accounts.decorators import hr_required, karyawan_required, manager_required
from attendance.models import Attendance
from core.models import Announcement, Department
from core.utils import get_greeting
from leaves.models import LeaveRequest

from .models import Employee


@karyawan_required
def karyawan_dashboard(request):
    employee = request.user.employee
    today = timezone.localdate()
    announcement = Announcement.objects.filter(is_active=True).first()
    today_attendance = Attendance.objects.filter(employee=employee, tanggal=today).first()

    month_qs = Attendance.objects.filter(employee=employee, tanggal__year=today.year, tanggal__month=today.month)
    hadir_count = month_qs.filter(status__in=(Attendance.STATUS_HADIR, Attendance.STATUS_TELAT)).count()
    total_hari = month_qs.count()
    kehadiran_pct = round((hadir_count / total_hari) * 100) if total_hari else 0

    leave_balance = employee.leave_balances.filter(year=today.year).first()

    activities = []
    for a in Attendance.objects.filter(employee=employee).order_by("-tanggal")[:5]:
        activities.append({
            "kind": "attendance",
            "obj": a,
            "sort_key": timezone.datetime.combine(a.tanggal, a.jam_masuk or timezone.datetime.min.time()),
        })
    for lr in employee.leave_requests.order_by("-created_at")[:5]:
        sort_key = timezone.make_naive(lr.created_at) if timezone.is_aware(lr.created_at) else lr.created_at
        activities.append({"kind": "leave", "obj": lr, "sort_key": sort_key})
    activities.sort(key=lambda x: x["sort_key"], reverse=True)
    activities = activities[:5]

    context = {
        "employee": employee,
        "announcement": announcement,
        "today_attendance": today_attendance,
        "hadir_count": hadir_count,
        "total_hari": total_hari,
        "kehadiran_pct": kehadiran_pct,
        "leave_balance": leave_balance,
        "activities": activities,
        "greeting": get_greeting(),
        "late_threshold": Attendance.LATE_THRESHOLD,
    }
    return render(request, "dashboard/karyawan.html", context)


@manager_required
def manager_dashboard(request):
    manager_employee = request.user.employee
    today = timezone.localdate()

    team = list(Employee.objects.filter(manager=manager_employee).select_related("departemen"))
    team_count = len(team)

    today_attendance_map = {
        a.employee_id: a for a in Attendance.objects.filter(employee__in=team, tanggal=today)
    }
    hadir_today = sum(
        1 for a in today_attendance_map.values()
        if a.status in (Attendance.STATUS_HADIR, Attendance.STATUS_TELAT)
    )
    cuti_today = sum(1 for a in today_attendance_map.values() if a.status == Attendance.STATUS_CUTI)

    pending_requests_qs = LeaveRequest.objects.filter(
        employee__manager=manager_employee, status=LeaveRequest.STATUS_PENDING
    ).select_related("employee", "leave_type").order_by("-created_at")
    pending_count = pending_requests_qs.count()

    team_status = [
        {"employee": emp, "attendance": today_attendance_map.get(emp.id)}
        for emp in team
    ]

    context = {
        "employee": manager_employee,
        "announcement": Announcement.objects.filter(is_active=True).first(),
        "team_count": team_count,
        "hadir_today": hadir_today,
        "cuti_today": cuti_today,
        "pending_count": pending_count,
        "pending_requests": pending_requests_qs[:3],
        "team_status": team_status,
        "greeting": get_greeting(),
    }
    return render(request, "dashboard/manager.html", context)


@hr_required
def hr_dashboard(request):
    today = timezone.localdate()
    employee = request.user.employee
    all_employees = Employee.objects.filter(is_active=True)
    total_karyawan = all_employees.count()

    today_attendance = Attendance.objects.filter(tanggal=today)
    hadir_today = today_attendance.filter(
        status__in=(Attendance.STATUS_HADIR, Attendance.STATUS_TELAT)
    ).count()
    cuti_izin_today = today_attendance.filter(
        status__in=(Attendance.STATUS_CUTI, Attendance.STATUS_IZIN)
    ).count()
    telat_today = today_attendance.filter(status=Attendance.STATUS_TELAT).count()
    hadir_pct = round((hadir_today / total_karyawan) * 100) if total_karyawan else 0

    dept_stats = []
    for dept in Department.objects.all():
        dept_employees = all_employees.filter(departemen=dept)
        count = dept_employees.count()
        if not count:
            continue
        dept_hadir = Attendance.objects.filter(
            employee__in=dept_employees, tanggal=today,
            status__in=(Attendance.STATUS_HADIR, Attendance.STATUS_TELAT),
        ).count()
        dept_stats.append({"name": dept.name, "pct": round((dept_hadir / count) * 100)})

    pending_total = LeaveRequest.objects.filter(status=LeaveRequest.STATUS_PENDING).count()
    new_employees = all_employees.filter(
        tanggal_masuk__year=today.year, tanggal_masuk__month=today.month
    ).count()

    context = {
        "employee": employee,
        "announcement": Announcement.objects.filter(is_active=True).first(),
        "total_karyawan": total_karyawan,
        "hadir_today": hadir_today,
        "hadir_on_time": hadir_today - telat_today,
        "belum_checkin": total_karyawan - hadir_today - cuti_izin_today,
        "hadir_pct": hadir_pct,
        "cuti_izin_today": cuti_izin_today,
        "telat_today": telat_today,
        "dept_stats": dept_stats,
        "pending_total": pending_total,
        "new_employees": new_employees,
        "greeting": get_greeting(),
    }
    return render(request, "dashboard/hr.html", context)


@hr_required
def hr_karyawan_list(request):
    query = request.GET.get("q", "").strip()
    employees = Employee.objects.filter(is_active=True).select_related("departemen").order_by("nama_lengkap")
    if query:
        from django.db.models import Q
        employees = employees.filter(
            Q(nama_lengkap__icontains=query) | Q(nik__icontains=query) | Q(departemen__name__icontains=query)
        )
    context = {
        "employees": employees,
        "query": query,
        "total_count": Employee.objects.filter(is_active=True).count(),
    }
    return render(request, "employees/hr_karyawan.html", context)
