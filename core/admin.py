from django.contrib import admin

from .models import Announcement, Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "created_at")
    search_fields = ("name", "code")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "priority", "is_active", "active_until", "created_at")
    list_filter = ("priority", "is_active")
    search_fields = ("title", "content")
