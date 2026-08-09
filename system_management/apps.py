from django.apps import AppConfig


class SystemManagementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "system_management"
    verbose_name = "内嵌后台管理"

    def ready(self):
        from . import signals  # noqa: F401
