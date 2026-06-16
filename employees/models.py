from django.conf import settings
from django.db import models
from django.utils import timezone


class Employee(models.Model):
    GENDER_L = "L"
    GENDER_P = "P"
    GENDER_CHOICES = [
        (GENDER_L, "Laki-laki"),
        (GENDER_P, "Perempuan"),
    ]

    STATUS_TETAP = "tetap"
    STATUS_KONTRAK = "kontrak"
    STATUS_MAGANG = "magang"
    STATUS_CHOICES = [
        (STATUS_TETAP, "Karyawan Tetap"),
        (STATUS_KONTRAK, "Kontrak"),
        (STATUS_MAGANG, "Magang"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, verbose_name="pengguna", on_delete=models.CASCADE, related_name="employee"
    )
    nik = models.CharField("NIK", max_length=7, unique=True)
    nama_lengkap = models.CharField("nama lengkap", max_length=150)
    jabatan = models.CharField("jabatan", max_length=100)
    departemen = models.ForeignKey(
        "core.Department", verbose_name="departemen", on_delete=models.PROTECT, related_name="employees"
    )
    manager = models.ForeignKey(
        "self",
        verbose_name="manager",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="anggota_tim",
    )
    tanggal_masuk = models.DateField("tanggal masuk")
    tanggal_lahir = models.DateField("tanggal lahir")
    jenis_kelamin = models.CharField("jenis kelamin", max_length=1, choices=GENDER_CHOICES)
    alamat = models.TextField("alamat", blank=True)
    no_hp = models.CharField("no HP", max_length=20, blank=True)
    status_karyawan = models.CharField(
        "status karyawan", max_length=10, choices=STATUS_CHOICES, default=STATUS_TETAP
    )
    lokasi_kerja = models.CharField("lokasi kerja", max_length=100, blank=True)
    is_active = models.BooleanField("aktif", default=True)

    class Meta:
        verbose_name = "Karyawan"
        verbose_name_plural = "Karyawan"
        ordering = ["nama_lengkap"]

    def __str__(self):
        return f"{self.nama_lengkap} ({self.nik})"

    @property
    def masa_kerja(self):
        today = timezone.now().date()
        years = today.year - self.tanggal_masuk.year
        months = today.month - self.tanggal_masuk.month
        if today.day < self.tanggal_masuk.day:
            months -= 1
        if months < 0:
            years -= 1
            months += 12
        return f"{years} tahun {months} bulan"

    @property
    def avatar_initials(self):
        words = self.nama_lengkap.split()
        if not words:
            return ""
        if len(words) == 1:
            return words[0][:2].upper()
        return (words[0][0] + words[1][0]).upper()

    @property
    def full_role_line(self):
        return f"{self.jabatan} · Departemen {self.departemen.name}"
