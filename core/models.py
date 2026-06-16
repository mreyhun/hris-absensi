from django.db import models


class Department(models.Model):
    name = models.CharField("nama departemen", max_length=100, unique=True)
    code = models.CharField("kode", max_length=10, unique=True)
    created_at = models.DateTimeField("dibuat pada", auto_now_add=True)

    class Meta:
        verbose_name = "Departemen"
        verbose_name_plural = "Departemen"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Announcement(models.Model):
    PRIORITY_INFO = "info"
    PRIORITY_PENTING = "penting"
    PRIORITY_MENDESAK = "mendesak"
    PRIORITY_CHOICES = [
        (PRIORITY_INFO, "Info"),
        (PRIORITY_PENTING, "Penting"),
        (PRIORITY_MENDESAK, "Mendesak"),
    ]

    title = models.CharField("judul", max_length=200)
    content = models.TextField("isi pengumuman")
    priority = models.CharField("prioritas", max_length=10, choices=PRIORITY_CHOICES, default=PRIORITY_INFO)
    active_until = models.DateField("aktif hingga", null=True, blank=True)
    is_active = models.BooleanField("aktif", default=True)
    created_at = models.DateTimeField("dibuat pada", auto_now_add=True)

    class Meta:
        verbose_name = "Pengumuman"
        verbose_name_plural = "Pengumuman"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
