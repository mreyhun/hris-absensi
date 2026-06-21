from datetime import date, timedelta

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone

from accounts.decorators import hr_required, karyawan_required, manager_required
from attendance.models import Attendance
from core.exports import (
    STATUS_LABELS, bulan_id, excel_response, pdf_response,
    render_pdf, set_col_widths, style_header_row,
)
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
        employees = employees.filter(
            Q(nama_lengkap__icontains=query) | Q(nik__icontains=query) | Q(departemen__name__icontains=query)
        )
    context = {
        "employees": employees,
        "query": query,
        "total_count": Employee.objects.filter(is_active=True).count(),
    }
    return render(request, "employees/hr_karyawan.html", context)


def _parse_month(param, today):
    if param:
        try:
            year, month = (int(p) for p in param.split("-"))
            return year, month
        except (ValueError, TypeError):
            pass
    return today.year, today.month


def _month_nav(year, month):
    first = date(year, month, 1)
    prev = first - timedelta(days=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return f"{prev.year}-{prev.month:02d}", f"{nxt.year}-{nxt.month:02d}"


def _attendance_counts(employee, year, month):
    records = Attendance.objects.filter(employee=employee, tanggal__year=year, tanggal__month=month)
    counts = {s: 0 for s, _ in Attendance.STATUS_CHOICES}
    for r in records:
        counts[r.status] = counts.get(r.status, 0) + 1
    total = records.count()
    hadir_count = counts.get("hadir", 0) + counts.get("telat", 0)
    rate = round((hadir_count / total) * 100) if total else 0
    return counts, total, hadir_count, rate


def _today_pill(attendance):
    if not attendance:
        return "Belum check-in", "pill-pending"
    s = attendance.status
    if s == "hadir":
        return "Hadir", "pill-present"
    if s == "telat":
        late_mins = 0
        if attendance.jam_masuk:
            masuk = attendance.jam_masuk.hour * 60 + attendance.jam_masuk.minute
            late_mins = masuk - (8 * 60 + 15)
        label = f"Telat {late_mins}m" if late_mins > 0 else "Telat"
        return label, "pill-late"
    if s in ("cuti", "izin"):
        return s.capitalize(), "pill-info"
    return s.capitalize(), "pill-alpha"


@manager_required
def manager_tim(request):
    manager_employee = request.user.employee
    today = timezone.localdate()
    query = request.GET.get("q", "").strip()

    team_qs = Employee.objects.filter(manager=manager_employee, is_active=True).select_related("departemen", "user")
    if query:
        team_qs = team_qs.filter(
            Q(nama_lengkap__icontains=query) | Q(nik__icontains=query) | Q(jabatan__icontains=query)
        )

    today_map = {
        a.employee_id: a
        for a in Attendance.objects.filter(employee__manager=manager_employee, tanggal=today)
    }

    team_data = []
    for emp in team_qs:
        _, total, hadir_count, rate = _attendance_counts(emp, today.year, today.month)
        label, pill = _today_pill(today_map.get(emp.id))
        team_data.append({
            "employee": emp,
            "kehadiran_pct": rate,
            "today_label": label,
            "today_pill": pill,
        })

    dept_name = manager_employee.departemen.name if manager_employee.departemen else "Tim"
    total_team = Employee.objects.filter(manager=manager_employee, is_active=True).count()

    context = {
        "team_data": team_data,
        "query": query,
        "dept_name": dept_name,
        "total_team": total_team,
        "today": today,
    }
    return render(request, "employees/manager_tim.html", context)


@manager_required
def manager_rekap_tim(request):
    manager_employee = request.user.employee
    today = timezone.localdate()
    year, month = _parse_month(request.GET.get("month"), today)
    prev_month, next_month = _month_nav(year, month)
    member_q = request.GET.get("member_q", "").strip()

    team_qs = Employee.objects.filter(manager=manager_employee, is_active=True).select_related("departemen", "user")

    all_member_data = []
    total_hadir = total_telat = total_cuti = total_izin = total_sakit = total_alpha = total_records = 0

    for emp in team_qs:
        counts, total, hadir_count, rate = _attendance_counts(emp, year, month)
        total_hadir += hadir_count
        total_telat += counts.get("telat", 0)
        total_cuti += counts.get("cuti", 0)
        total_izin += counts.get("izin", 0)
        total_sakit += counts.get("sakit", 0)
        total_alpha += counts.get("alpha", 0)
        total_records += total
        all_member_data.append({
            "employee": emp,
            "hadir": counts.get("hadir", 0),
            "telat": counts.get("telat", 0),
            "cuti": counts.get("cuti", 0),
            "izin": counts.get("izin", 0),
            "sakit": counts.get("sakit", 0),
            "alpha": counts.get("alpha", 0),
            "total": total,
            "kehadiran_pct": rate,
        })

    team_count = len(all_member_data)
    avg_kehadiran = round((total_hadir / total_records) * 100) if total_records else 0
    above_90 = sum(1 for m in all_member_data if m["kehadiran_pct"] >= 90)

    ranked = sorted(all_member_data, key=lambda m: (-m["kehadiran_pct"], m["telat"]))
    top_performers = []
    for i, m in enumerate(ranked[:3]):
        badge = "Terbaik" if i == 0 else "Sangat baik"
        top_performers.append({**m, "rank": i + 1, "badge": badge, "badge_pill": "pill-present"})
    if len(ranked) > 3:
        worst = ranked[-1]
        top_performers.append({**worst, "rank": len(ranked), "badge": "Perlu perhatian", "badge_pill": "pill-late"})

    if member_q:
        filtered_members = [
            m for m in all_member_data
            if member_q.lower() in m["employee"].nama_lengkap.lower() or member_q in m["employee"].nik
        ]
    else:
        filtered_members = all_member_data

    circ = 346
    hadir_arc = round((total_hadir / total_records) * circ) if total_records else 0
    absent_arc = round(((total_cuti + total_izin + total_sakit) / total_records) * circ) if total_records else 0
    telat_arc = round((total_telat / total_records) * circ) if total_records else 0

    dept_name = manager_employee.departemen.name if manager_employee.departemen else "Tim"

    context = {
        "dept_name": dept_name,
        "team_count": team_count,
        "year": year,
        "month": month,
        "prev_month": prev_month,
        "next_month": next_month,
        "avg_kehadiran": avg_kehadiran,
        "above_90": above_90,
        "total_hadir": total_hadir,
        "total_records": total_records,
        "total_telat": total_telat,
        "total_cuti": total_cuti,
        "total_izin": total_izin,
        "total_sakit": total_sakit,
        "total_alpha": total_alpha,
        "top_performers": top_performers,
        "member_data": filtered_members,
        "member_q": member_q,
        "hadir_arc": hadir_arc,
        "absent_arc": absent_arc,
        "telat_arc": telat_arc,
        "hadir_offset": 0,
        "absent_offset": hadir_arc,
        "telat_offset": hadir_arc + absent_arc,
    }
    return render(request, "employees/manager_rekap_tim.html", context)


@hr_required
def hr_laporan(request):
    today = timezone.localdate()
    year, month = _parse_month(request.GET.get("month"), today)
    prev_month, next_month = _month_nav(year, month)
    query = request.GET.get("q", "").strip()
    divisi = request.GET.get("divisi", "").strip()

    employees_qs = Employee.objects.filter(is_active=True).select_related("departemen", "user")
    if query:
        employees_qs = employees_qs.filter(
            Q(nama_lengkap__icontains=query) | Q(nik__icontains=query)
        )
    if divisi:
        employees_qs = employees_qs.filter(departemen__name__icontains=divisi)

    all_employee_data = []
    total_hadir = total_telat = total_cuti = total_izin = total_sakit = total_alpha = total_records = 0

    for emp in employees_qs.order_by("nama_lengkap"):
        counts, total, hadir_count, rate = _attendance_counts(emp, year, month)
        total_hadir += hadir_count
        total_telat += counts.get("telat", 0)
        total_cuti += counts.get("cuti", 0)
        total_izin += counts.get("izin", 0)
        total_sakit += counts.get("sakit", 0)
        total_alpha += counts.get("alpha", 0)
        total_records += total
        all_employee_data.append({
            "employee": emp,
            "hadir": counts.get("hadir", 0),
            "telat": counts.get("telat", 0),
            "cuti": counts.get("cuti", 0),
            "izin": counts.get("izin", 0),
            "sakit": counts.get("sakit", 0),
            "alpha": counts.get("alpha", 0),
            "total": total,
            "kehadiran_pct": rate,
        })

    total_karyawan = Employee.objects.filter(is_active=True).count()
    dept_count = Department.objects.count()
    avg_kehadiran = round((total_hadir / total_records) * 100) if total_records else 0
    above_90_count = sum(1 for m in all_employee_data if m["kehadiran_pct"] >= 90)
    departments = Department.objects.order_by("name")

    paginator = Paginator(all_employee_data, 20)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "year": year,
        "month": month,
        "prev_month": prev_month,
        "next_month": next_month,
        "query": query,
        "divisi": divisi,
        "total_karyawan": total_karyawan,
        "dept_count": dept_count,
        "avg_kehadiran": avg_kehadiran,
        "above_90_count": above_90_count,
        "total_hadir": total_hadir,
        "total_records": total_records,
        "total_telat": total_telat,
        "total_cuti": total_cuti,
        "total_izin": total_izin,
        "total_sakit": total_sakit,
        "total_alpha": total_alpha,
        "departments": departments,
        "page_obj": page_obj,
        "paginator": paginator,
    }
    return render(request, "employees/hr_laporan.html", context)


def _build_team_data_for_export(manager_employee, year, month):
    """Return (team_qs, member_rows, aggregates) for export views."""
    team_qs = Employee.objects.filter(manager=manager_employee, is_active=True).select_related("departemen")
    rows = []
    total_hadir = total_telat = total_cuti = total_izin = total_sakit = total_alpha = total_records = 0
    for emp in team_qs:
        counts, total, hadir_count, rate = _attendance_counts(emp, year, month)
        total_hadir += hadir_count
        total_telat += counts.get("telat", 0)
        total_cuti += counts.get("cuti", 0)
        total_izin += counts.get("izin", 0)
        total_sakit += counts.get("sakit", 0)
        total_alpha += counts.get("alpha", 0)
        total_records += total
        rows.append({
            "employee": emp,
            "hadir": counts.get("hadir", 0),
            "telat": counts.get("telat", 0),
            "cuti": counts.get("cuti", 0),
            "izin": counts.get("izin", 0),
            "sakit": counts.get("sakit", 0),
            "alpha": counts.get("alpha", 0),
            "kehadiran_pct": rate,
        })
    avg = round((total_hadir / total_records) * 100) if total_records else 0
    return rows, {
        "avg_kehadiran": avg,
        "total_hadir": total_hadir,
        "total_telat": total_telat,
        "total_cuti": total_cuti,
        "total_izin": total_izin,
        "total_sakit": total_sakit,
        "total_alpha": total_alpha,
        "total_records": total_records,
    }


@manager_required
def manager_rekap_tim_export(request):
    manager_employee = request.user.employee
    today = timezone.localdate()
    year, month = _parse_month(request.GET.get("month"), today)
    fmt = request.GET.get("format", "excel")

    rows, agg = _build_team_data_for_export(manager_employee, year, month)
    dept_name = manager_employee.departemen.name if manager_employee.departemen else "Tim"
    periode = f"{year}-{month:02d}"

    if fmt == "excel":
        import openpyxl
        from openpyxl.styles import Alignment, Font

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Rekap Tim"

        ws.append([f"REKAP KEHADIRAN TIM - {dept_name.upper()}"])
        ws.append(["Periode", f"{bulan_id(month)} {year}"])
        ws.append(["Rata-rata kehadiran", f"{agg['avg_kehadiran']}%"])
        ws.append(["Total hari hadir", agg["total_hadir"]])
        ws.append(["Total keterlambatan", agg["total_telat"]])
        ws.append(["Total cuti/izin/sakit", agg["total_cuti"] + agg["total_izin"] + agg["total_sakit"]])
        ws.append([])

        ws.append(["Nama", "NIK", "Hadir", "Telat", "Cuti", "Izin", "Sakit", "Alpha", "Tingkat"])
        style_header_row(ws, 8)

        for m in rows:
            ws.append([
                m["employee"].nama_lengkap,
                m["employee"].nik,
                m["hadir"], m["telat"], m["cuti"],
                m["izin"], m["sakit"], m["alpha"],
                f"{m['kehadiran_pct']}%",
            ])

        set_col_widths(ws, [("A", 24), ("B", 10), ("C", 8), ("D", 8),
                             ("E", 8), ("F", 8), ("G", 8), ("H", 8), ("I", 10)])
        ws["A1"].font = Font(bold=True, size=13)

        resp = excel_response(f"rekap-tim-{dept_name.lower().replace(' ', '-')}-{periode}.xlsx")
        wb.save(resp)
        return resp

    # PDF
    context = {
        "dept_name": dept_name,
        "year": year,
        "month": month,
        "bulan": bulan_id(month),
        "member_data": rows,
        **agg,
    }
    resp = pdf_response(f"rekap-tim-{dept_name.lower().replace(' ', '-')}-{periode}.pdf")
    return render_pdf("exports/rekap_tim_pdf.html", context, resp)


def _build_company_data_for_export(year, month):
    """Return (employee_rows, aggregates) for HR export."""
    employees_qs = Employee.objects.filter(is_active=True).select_related("departemen").order_by("nama_lengkap")
    rows = []
    total_hadir = total_telat = total_cuti = total_izin = total_sakit = total_alpha = total_records = 0
    for emp in employees_qs:
        counts, total, hadir_count, rate = _attendance_counts(emp, year, month)
        total_hadir += hadir_count
        total_telat += counts.get("telat", 0)
        total_cuti += counts.get("cuti", 0)
        total_izin += counts.get("izin", 0)
        total_sakit += counts.get("sakit", 0)
        total_alpha += counts.get("alpha", 0)
        total_records += total
        rows.append({
            "employee": emp,
            "hadir": counts.get("hadir", 0),
            "telat": counts.get("telat", 0),
            "cuti": counts.get("cuti", 0),
            "izin": counts.get("izin", 0),
            "sakit": counts.get("sakit", 0),
            "alpha": counts.get("alpha", 0),
            "kehadiran_pct": rate,
        })
    avg = round((total_hadir / total_records) * 100) if total_records else 0
    return rows, {
        "avg_kehadiran": avg,
        "total_hadir": total_hadir,
        "total_telat": total_telat,
        "total_cuti": total_cuti,
        "total_izin": total_izin,
        "total_sakit": total_sakit,
        "total_alpha": total_alpha,
        "total_records": total_records,
    }


@hr_required
def hr_laporan_export(request):
    today = timezone.localdate()
    year, month = _parse_month(request.GET.get("month"), today)
    fmt = request.GET.get("format", "excel")
    periode = f"{year}-{month:02d}"

    rows, agg = _build_company_data_for_export(year, month)
    total_karyawan = Employee.objects.filter(is_active=True).count()
    dept_count = Department.objects.count()

    if fmt == "excel":
        import openpyxl
        from openpyxl.styles import Font

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Laporan Perusahaan"

        ws.append(["LAPORAN REKAP KEHADIRAN PERUSAHAAN"])
        ws.append(["Periode", f"{bulan_id(month)} {year}"])
        ws.append(["Total karyawan", total_karyawan])
        ws.append(["Rata-rata kehadiran", f"{agg['avg_kehadiran']}%"])
        ws.append(["Total hari hadir", agg["total_hadir"]])
        ws.append(["Total keterlambatan", agg["total_telat"]])
        ws.append(["Total cuti/izin/sakit", agg["total_cuti"] + agg["total_izin"] + agg["total_sakit"]])
        ws.append([])

        ws.append(["NIK", "Nama", "Divisi", "Hadir", "Telat", "Cuti", "Izin", "Sakit", "Alpha", "Tingkat"])
        style_header_row(ws, 9)

        for m in rows:
            ws.append([
                m["employee"].nik,
                m["employee"].nama_lengkap,
                m["employee"].departemen.name,
                m["hadir"], m["telat"], m["cuti"],
                m["izin"], m["sakit"], m["alpha"],
                f"{m['kehadiran_pct']}%",
            ])

        set_col_widths(ws, [("A", 10), ("B", 24), ("C", 18), ("D", 8), ("E", 8),
                             ("F", 8), ("G", 8), ("H", 8), ("I", 8), ("J", 10)])
        ws["A1"].font = Font(bold=True, size=13)

        resp = excel_response(f"laporan-perusahaan-{periode}.xlsx")
        wb.save(resp)
        return resp

    # PDF
    context = {
        "year": year,
        "month": month,
        "bulan": bulan_id(month),
        "total_karyawan": total_karyawan,
        "dept_count": dept_count,
        "employee_data": rows,
        **agg,
    }
    resp = pdf_response(f"laporan-perusahaan-{periode}.pdf")
    return render_pdf("exports/laporan_hr_pdf.html", context, resp)
