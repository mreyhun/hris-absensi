from datetime import timedelta

from django.conf import settings
from django.db import models


class LeaveType(models.Model):
    nama = models.CharField("nama jenis cuti", max_length=100, unique=True)
    requires_attachment = models.BooleanField("wajib lampiran", default=False)
    default_quota = models.IntegerField("kuota default (hari)", default=0)

    class Meta:
        verbose_name = "Jenis Cuti"
        verbose_name_plural = "Jenis Cuti"
        ordering = ["nama"]

    def __str__(self):
        return self.nama


class LeaveBalance(models.Model):
    employee = models.ForeignKey(
        "employees.Employee", verbose_name="karyawan", on_delete=models.CASCADE, related_name="leave_balances"
    )
    year = models.IntegerField("tahun")
    total_days = models.IntegerField("total hari", default=12)
    used_days = models.IntegerField("hari terpakai", default=0)

    class Meta:
        verbose_name = "Saldo Cuti"
        verbose_name_plural = "Saldo Cuti"
        unique_together = ("employee", "year")
        ordering = ["-year"]

    def __str__(self):
        return f"{self.employee.nama_lengkap} · {self.year}"

    @property
    def sisa(self):
        return self.total_days - self.used_days


class LeaveRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Menunggu"),
        (STATUS_APPROVED, "Disetujui"),
        (STATUS_REJECTED, "Ditolak"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", verbose_name="karyawan", on_delete=models.CASCADE, related_name="leave_requests"
    )
    leave_type = models.ForeignKey(
        LeaveType, verbose_name="jenis cuti", on_delete=models.PROTECT, related_name="leave_requests"
    )
    tanggal_mulai = models.DateField("tanggal mulai")
    tanggal_selesai = models.DateField("tanggal selesai")
    alasan = models.TextField("alasan pengajuan")
    status = models.CharField("status", max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="disetujui oleh",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_leave_requests",
    )
    approved_at = models.DateTimeField("disetujui pada", null=True, blank=True)
    hr_cc_sent_at = models.DateTimeField("tembusan HR dikirim pada", null=True, blank=True)
    created_at = models.DateTimeField("diajukan pada", auto_now_add=True)

    class Meta:
        verbose_name = "Pengajuan Cuti"
        verbose_name_plural = "Pengajuan Cuti"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.nama_lengkap} · {self.leave_type.nama} · {self.tanggal_mulai}"

    @property
    def jumlah_hari(self):
        days = 0
        current = self.tanggal_mulai
        while current <= self.tanggal_selesai:
            if current.weekday() < 5:
                days += 1
            current += timedelta(days=1)
        return days
