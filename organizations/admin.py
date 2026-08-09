from django.contrib import admin

from .models import Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "leader", "is_active", "legacy_id")
    list_filter = ("is_active",)
    search_fields = ("name", "leader", "phone")
    ordering = ("order", "id")

