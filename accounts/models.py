from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email harus diisi")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "hr")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_KARYAWAN = "karyawan"
    ROLE_MANAGER = "manager"
    ROLE_HR = "hr"
    ROLE_CHOICES = [
        (ROLE_KARYAWAN, "Karyawan"),
        (ROLE_MANAGER, "Manager"),
        (ROLE_HR, "HR & Admin"),
    ]

    email = models.EmailField("alamat email", unique=True)
    first_name = models.CharField("nama depan", max_length=150, blank=True)
    last_name = models.CharField("nama belakang", max_length=150, blank=True)
    role = models.CharField("peran", max_length=10, choices=ROLE_CHOICES, default=ROLE_KARYAWAN)
    is_staff = models.BooleanField("status staff", default=False)
    is_active = models.BooleanField("aktif", default=True)
    date_joined = models.DateTimeField("tanggal bergabung", default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "Pengguna"
        verbose_name_plural = "Pengguna"

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def get_short_name(self):
        return self.first_name or self.email
