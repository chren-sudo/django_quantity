from django.conf import settings
from django.db import models


class OperationLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="操作人",
        null=True,
        blank=True,
        related_name="operation_logs",
        on_delete=models.SET_NULL,
    )
    action = models.CharField("操作类型", max_length=40)
    target = models.CharField("操作对象", max_length=200, blank=True)
    detail = models.TextField("操作说明", blank=True)
    ip_address = models.GenericIPAddressField("IP 地址", null=True, blank=True)
    created_at = models.DateTimeField("操作时间", auto_now_add=True)

    class Meta:
        verbose_name = "操作日志"
        verbose_name_plural = verbose_name
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.actor or '系统'} · {self.action}"


class LoginLog(models.Model):
    class Result(models.TextChoices):
        SUCCESS = "success", "成功"
        FAILED = "failed", "失败"
        LOGOUT = "logout", "退出"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="用户",
        null=True,
        blank=True,
        related_name="login_logs",
        on_delete=models.SET_NULL,
    )
    username = models.CharField("登录账号", max_length=150, blank=True)
    result = models.CharField("结果", max_length=20, choices=Result.choices)
    ip_address = models.GenericIPAddressField("IP 地址", null=True, blank=True)
    user_agent = models.CharField("客户端", max_length=500, blank=True)
    message = models.CharField("说明", max_length=255, blank=True)
    created_at = models.DateTimeField("时间", auto_now_add=True)

    class Meta:
        verbose_name = "登录日志"
        verbose_name_plural = verbose_name
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.username or '未知账号'} · {self.get_result_display()}"
