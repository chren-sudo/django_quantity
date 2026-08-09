from django.contrib import admin

from .models import LoginLog, OperationLog


@admin.register(OperationLog)
class OperationLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target", "ip_address")
    list_filter = ("action", "created_at")
    search_fields = ("actor__username", "target", "detail")
    readonly_fields = ("actor", "action", "target", "detail", "ip_address", "created_at")


@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "username", "result", "ip_address")
    list_filter = ("result", "created_at")
    search_fields = ("username", "ip_address")
    readonly_fields = ("user", "username", "result", "ip_address", "user_agent", "message", "created_at")
