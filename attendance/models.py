from datetime import datetime, time

from django.db import models


class Attendance(models.Model):
    STATUS_HADIR = "hadir"
    STATUS_TELAT = "telat"
    STATUS_CUTI = "cuti"
    STATUS_IZIN = "izin"
    STATUS_SAKIT = "sakit"
    STATUS_ALPHA = "alpha"
    STATUS_CHOICES = [
        (STATUS_HADIR, "Hadir"),
        (STATUS_TELAT, "Telat"),
        (STATUS_CUTI, "Cuti"),
        (STATUS_IZIN, "Izin"),
        (STATUS_SAKIT, "Sakit"),
        (STATUS_ALPHA, "Alpha"),
    ]

    LATE_THRESHOLD = time(8, 15)

    employee = models.ForeignKey(
        "employees.Employee", verbose_name="karyawan", on_delete=models.CASCADE, related_name="attendances"
    )
    tanggal = models.DateField("tanggal")
    jam_masuk = models.TimeField("jam masuk", null=True, blank=True)
    jam_pulang = models.TimeField("jam pulang", null=True, blank=True)
    status = models.CharField("status", max_length=10, choices=STATUS_CHOICES, default=STATUS_HADIR)
    catatan = models.CharField("catatan", max_length=255, blank=True)

    class Meta:
        verbose_name = "Presensi"
        verbose_name_plural = "Presensi"
        ordering = ["-tanggal"]
        unique_together = ("employee", "tanggal")

    def __str__(self):
        return f"{self.employee.nama_lengkap} · {self.tanggal}"

    @property
    def durasi_kerja(self):
        if not self.jam_masuk or not self.jam_pulang:
            return None
        masuk = datetime.combine(self.tanggal, self.jam_masuk)
        pulang = datetime.combine(self.tanggal, self.jam_pulang)
        delta = pulang - masuk
        total_minutes = int(delta.total_seconds() // 60)
        hours, minutes = divmod(total_minutes, 60)
        return f"{hours}j {minutes}m"

    @property
    def is_late(self):
        return bool(self.jam_masuk and self.jam_masuk > self.LATE_THRESHOLD)
