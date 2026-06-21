import random
from datetime import date, datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from attendance.models import Attendance
from core.models import Announcement, Department
from employees.models import Employee
from leaves.models import LeaveBalance, LeaveRequest, LeaveType

DEMO_PASSWORD = "demo1234"
SUPERUSER_EMAIL = "admin@hris.local"
SUPERUSER_PASSWORD = "admin1234"


def random_time(start_h, start_m, end_h, end_m):
    start_total = start_h * 60 + start_m
    end_total = end_h * 60 + end_m
    total = random.randint(start_total, end_total)
    return time(total // 60, total % 60)


def working_days_backward(end_date, count):
    days = []
    current = end_date
    while len(days) < count:
        if current.weekday() < 5:
            days.append(current)
        current -= timedelta(days=1)
    return days


LATE_NOTES = ["Macet di Pasteur", "Ban kendaraan bocor", "Antar anak ke sekolah", ""]


class Command(BaseCommand):
    help = "Seed demo data for HRIS - Sistem Absensi"

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Clear existing data before seeding")

    def handle(self, *args, **options):
        random.seed(42)
        if options["flush"]:
            self.flush_data()

        with transaction.atomic():
            departments = self.create_departments()
            users_employees = self.create_employees(departments)
            self.create_leave_types_and_balances(users_employees)
            self.create_attendance(users_employees)
            self.create_leave_requests(users_employees)
            self.create_announcement()
            self.create_superuser()

        self.stdout.write(self.style.SUCCESS("Seed data berhasil dibuat."))
        self.stdout.write(f"  Departemen: {Department.objects.count()}")
        self.stdout.write(f"  Karyawan:   {Employee.objects.count()}")
        self.stdout.write(f"  Presensi:   {Attendance.objects.count()}")
        self.stdout.write(f"  Pengajuan cuti: {LeaveRequest.objects.count()}")

    def flush_data(self):
        self.stdout.write("Menghapus data lama...")
        LeaveRequest.objects.all().delete()
        LeaveBalance.objects.all().delete()
        Attendance.objects.all().delete()
        Employee.objects.all().delete()
        Department.objects.all().delete()
        LeaveType.objects.all().delete()
        Announcement.objects.all().delete()
        User.objects.all().delete()

    def create_departments(self):
        data = [
            ("Operasional", "OPS"),
            ("IT & Engineering", "ITE"),
            ("Marketing", "MKT"),
            ("Keuangan", "FIN"),
            ("HR & Admin", "HRD"),
        ]
        departments = {}
        for name, code in data:
            dept, _ = Department.objects.get_or_create(code=code, defaults={"name": name})
            departments[code] = dept
        return departments

    def make_user_and_employee(self, *, email, role, nik, nama_lengkap, jabatan, departemen, manager,
                                tanggal_masuk, tanggal_lahir, jenis_kelamin, no_hp, status_karyawan="tetap",
                                lokasi_kerja="Bandung", password=DEMO_PASSWORD):
        first_name = nama_lengkap.split()[0]
        user = User.objects.create_user(
            email=email, password=password, role=role, first_name=first_name,
        )
        employee = Employee.objects.create(
            user=user,
            nik=nik,
            nama_lengkap=nama_lengkap,
            jabatan=jabatan,
            departemen=departemen,
            manager=manager,
            tanggal_masuk=tanggal_masuk,
            tanggal_lahir=tanggal_lahir,
            jenis_kelamin=jenis_kelamin,
            alamat="Bandung, Jawa Barat",
            no_hp=no_hp,
            status_karyawan=status_karyawan,
            lokasi_kerja=lokasi_kerja,
        )
        return employee

    def create_employees(self, departments):
        ops = departments["OPS"]
        hrd = departments["HRD"]

        sari = self.make_user_and_employee(
            email="sari.wulandari@perusahaan.co.id", role=User.ROLE_MANAGER, nik="2019004",
            nama_lengkap="Sari Wulandari", jabatan="Manager Operasional", departemen=ops, manager=None,
            tanggal_masuk=date(2019, 3, 10), tanggal_lahir=date(1988, 8, 20), jenis_kelamin="P",
            no_hp="081234560004",
        )
        indah = self.make_user_and_employee(
            email="indah.permatasari@perusahaan.co.id", role=User.ROLE_HR, nik="2018002",
            nama_lengkap="Indah Permatasari", jabatan="HR Manager", departemen=hrd, manager=None,
            tanggal_masuk=date(2018, 8, 15), tanggal_lahir=date(1986, 5, 12), jenis_kelamin="P",
            no_hp="081234560002",
        )
        rey = self.make_user_and_employee(
            email="rey.aditya@perusahaan.co.id", role=User.ROLE_KARYAWAN, nik="2024001",
            nama_lengkap="Rey Aditya Pratama", jabatan="Staff Operasional", departemen=ops, manager=sari,
            tanggal_masuk=date(2024, 1, 4), tanggal_lahir=date(1998, 5, 15), jenis_kelamin="L",
            no_hp="081234560001",
        )

        others = [
            dict(email="b.suprapto@perusahaan.co.id", nik="2022004", nama_lengkap="Bambang Suprapto",
                 jabatan="Senior Staff", tanggal_masuk=date(2022, 3, 15), tanggal_lahir=date(1985, 2, 10),
                 jenis_kelamin="L"),
            dict(email="andi.d@perusahaan.co.id", nik="2023007", nama_lengkap="Andi Darmawan",
                 jabatan="Senior Staff", tanggal_masuk=date(2023, 6, 2), tanggal_lahir=date(1992, 11, 3),
                 jenis_kelamin="L"),
            dict(email="andika.n@perusahaan.co.id", nik="2023012", nama_lengkap="Andika Nugroho",
                 jabatan="Staff", tanggal_masuk=date(2023, 8, 10), tanggal_lahir=date(1995, 7, 22),
                 jenis_kelamin="L"),
            dict(email="dina.m@perusahaan.co.id", nik="2024003", nama_lengkap="Dina Maharani",
                 jabatan="Staff", tanggal_masuk=date(2024, 2, 15), tanggal_lahir=date(1997, 3, 18),
                 jenis_kelamin="P"),
            dict(email="fitri.h@perusahaan.co.id", nik="2024005", nama_lengkap="Fitri Handayani",
                 jabatan="Staff", tanggal_masuk=date(2024, 3, 20), tanggal_lahir=date(1996, 9, 9),
                 jenis_kelamin="P"),
            dict(email="nadia.l@perusahaan.co.id", nik="2024008", nama_lengkap="Nadia Larasati",
                 jabatan="Staff", tanggal_masuk=date(2024, 5, 2), tanggal_lahir=date(1998, 12, 1),
                 jenis_kelamin="P"),
            dict(email="yoga.s@perusahaan.co.id", nik="2025001", nama_lengkap="Yoga Saputra",
                 jabatan="Junior Staff", tanggal_masuk=date(2025, 1, 10), tanggal_lahir=date(2000, 4, 25),
                 jenis_kelamin="L"),
        ]

        employees = {"rey": rey, "sari": sari, "indah": indah}
        for idx, data in enumerate(others):
            emp = self.make_user_and_employee(
                email=data["email"], role=User.ROLE_KARYAWAN, nik=data["nik"],
                nama_lengkap=data["nama_lengkap"], jabatan=data["jabatan"], departemen=ops, manager=sari,
                tanggal_masuk=data["tanggal_masuk"], tanggal_lahir=data["tanggal_lahir"],
                jenis_kelamin=data["jenis_kelamin"], no_hp=f"08123456{1010 + idx}",
            )
            key = data["nama_lengkap"].split()[0].lower()
            employees[key] = emp

        return employees

    def create_leave_types_and_balances(self, employees):
        leave_types_data = [
            ("Cuti tahunan", False, 12),
            ("Izin", False, 0),
            ("Sakit", True, 0),
            ("Cuti melahirkan", True, 0),
            ("Cuti menikah", False, 0),
            ("Dinas luar", False, 0),
        ]
        leave_types = {}
        for nama, requires_attachment, quota in leave_types_data:
            lt, _ = LeaveType.objects.get_or_create(
                nama=nama, defaults={"requires_attachment": requires_attachment, "default_quota": quota}
            )
            leave_types[nama] = lt
        self.leave_types = leave_types

        year = timezone.localdate().year
        used_overrides = {"rey": 4, "sari": 3, "indah": 2}
        for key, employee in employees.items():
            used_days = used_overrides.get(key, random.randint(0, 6))
            LeaveBalance.objects.get_or_create(
                employee=employee, year=year, defaults={"total_days": 12, "used_days": used_days}
            )

    def create_attendance(self, employees):
        today = timezone.localdate()
        # Always seed today's record for Rey regardless of day-of-week, so the
        # check-in card demo state is correct even when seed runs on a weekend.
        Attendance.objects.get_or_create(
            employee=employees["rey"], tanggal=today,
            defaults={"jam_masuk": time(8, 2), "jam_pulang": None, "status": Attendance.STATUS_HADIR},
        )
        for key, employee in employees.items():
            num_days = random.randint(30, 45)
            days = working_days_backward(today, num_days)
            for day in days:
                if key == "rey" and day == today:
                    continue  # already created above

                roll = random.random()
                if roll < 0.85:
                    status = Attendance.STATUS_HADIR
                    jam_masuk = random_time(7, 50, 8, 14)
                    jam_pulang = random_time(17, 0, 18, 30)
                    catatan = ""
                elif roll < 0.95:
                    status = Attendance.STATUS_TELAT
                    jam_masuk = random_time(8, 16, 8, 30)
                    jam_pulang = random_time(17, 0, 17, 30)
                    catatan = random.choice(LATE_NOTES)
                else:
                    status = random.choice([Attendance.STATUS_CUTI, Attendance.STATUS_IZIN])
                    jam_masuk = None
                    jam_pulang = None
                    catatan = "Cuti tahunan" if status == Attendance.STATUS_CUTI else "Keperluan pribadi"

                if day == today and jam_pulang is not None:
                    jam_pulang = None

                Attendance.objects.get_or_create(
                    employee=employee, tanggal=day,
                    defaults={
                        "jam_masuk": jam_masuk, "jam_pulang": jam_pulang, "status": status, "catatan": catatan,
                    },
                )

    def create_leave_requests(self, employees):
        rey = employees["rey"]
        sari = employees["sari"]
        dina = employees["dina"]
        yoga = employees["yoga"]
        fitri = employees["fitri"]
        bambang = employees["bambang"]
        sari_user = sari.user

        tz = timezone.get_current_timezone()

        def aware(y, m, d, hh, mm):
            return timezone.make_aware(datetime(y, m, d, hh, mm), tz)

        historical = [
            dict(employee=rey, leave_type="Cuti tahunan", mulai=date(2026, 5, 4), selesai=date(2026, 5, 5),
                 alasan="Acara pernikahan saudara di Yogyakarta. Sudah berkoordinasi dengan tim untuk hand-over pekerjaan.",
                 status=LeaveRequest.STATUS_APPROVED, approved_at=aware(2026, 6, 8, 14, 22)),
            dict(employee=rey, leave_type="Izin", mulai=date(2026, 4, 25), selesai=date(2026, 4, 25),
                 alasan="Keperluan keluarga mendadak.",
                 status=LeaveRequest.STATUS_APPROVED, approved_at=aware(2026, 4, 22, 16, 5)),
            dict(employee=rey, leave_type="Cuti tahunan", mulai=date(2026, 3, 20), selesai=date(2026, 3, 21),
                 alasan="Menghadiri wisuda adik di Jakarta.",
                 status=LeaveRequest.STATUS_APPROVED, approved_at=aware(2026, 3, 15, 9, 18)),
            dict(employee=rey, leave_type="Cuti tahunan", mulai=date(2026, 2, 10), selesai=date(2026, 2, 10),
                 alasan="Acara keluarga di luar kota.",
                 status=LeaveRequest.STATUS_REJECTED, approved_at=aware(2026, 2, 2, 11, 40)),
        ]
        for item in historical:
            lr = LeaveRequest.objects.create(
                employee=item["employee"], leave_type=self.leave_types[item["leave_type"]],
                tanggal_mulai=item["mulai"], tanggal_selesai=item["selesai"], alasan=item["alasan"],
                status=item["status"], approved_by=sari_user, approved_at=item["approved_at"],
                hr_cc_sent_at=item["approved_at"],
            )

        pending = [
            dict(employee=rey, leave_type="Cuti tahunan", mulai=date(2026, 7, 7), selesai=date(2026, 7, 8),
                 alasan="Acara pernikahan saudara di Yogyakarta. Sudah berkoordinasi dengan tim untuk hand-over pekerjaan."),
            dict(employee=dina, leave_type="Izin", mulai=date(2026, 6, 17), selesai=date(2026, 6, 17),
                 alasan="Mengantar orang tua kontrol rutin ke RS Hasan Sadikin."),
            dict(employee=yoga, leave_type="Sakit", mulai=date(2026, 6, 16), selesai=date(2026, 6, 16),
                 alasan="Demam tinggi, diagnosis Tifus oleh dokter. Surat keterangan terlampir."),
            dict(employee=fitri, leave_type="Cuti tahunan", mulai=date(2026, 6, 25), selesai=date(2026, 6, 28),
                 alasan="Liburan keluarga ke Bali. Pengajuan jauh hari untuk memudahkan koordinasi tim."),
            dict(employee=bambang, leave_type="Dinas luar", mulai=date(2026, 6, 16), selesai=date(2026, 6, 18),
                 alasan="Pertemuan dengan vendor di Jakarta untuk project WPP STREAM 2026."),
        ]
        for item in pending:
            LeaveRequest.objects.create(
                employee=item["employee"], leave_type=self.leave_types[item["leave_type"]],
                tanggal_mulai=item["mulai"], tanggal_selesai=item["selesai"], alasan=item["alasan"],
                status=LeaveRequest.STATUS_PENDING,
            )

    def create_announcement(self):
        Announcement.objects.get_or_create(
            title="Cuti Bersama Idul Adha",
            defaults={
                "content": (
                    "Tanggal 17 Juni 2026 adalah cuti bersama Idul Adha. Karyawan yang ingin tambahan "
                    "libur silakan ajukan cuti tahunan maksimal H-3."
                ),
                "priority": Announcement.PRIORITY_PENTING,
                "active_until": date(2026, 6, 17),
                "is_active": True,
            },
        )

    def create_superuser(self):
        if not User.objects.filter(email=SUPERUSER_EMAIL).exists():
            User.objects.create_superuser(
                email=SUPERUSER_EMAIL, password=SUPERUSER_PASSWORD, first_name="Admin",
            )
