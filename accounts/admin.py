from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class QuantityUserAdmin(UserAdmin):
    list_display = (
        "username",
        "display_name",
        "department",
        "data_scope",
        "is_active",
        "is_staff",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "data_scope", "groups")
    search_fields = ("username", "first_name", "email", "phone")
    fieldsets = UserAdmin.fieldsets + (
        (
            "综合测评信息",
            {
                "fields": (
                    "legacy_id",
                    "department",
                    "phone",
                    "gender",
                    "avatar",
                    "data_scope",
                    "legacy_remark",
                )
            },
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "综合测评信息",
            {"fields": ("first_name", "department", "phone", "gender", "data_scope")},
        ),
    )

