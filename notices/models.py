from django.conf import settings
from django.db import models


class Notice(models.Model):
    legacy_id = models.BigIntegerField("原系统编号", unique=True, null=True, blank=True)
    title = models.CharField("标题", max_length=150)
    content = models.TextField("内容")
    notice_type = models.CharField(
        "类型", max_length=20, choices=(("notice", "通知"), ("announcement", "公告"))
    )
    is_active = models.BooleanField("发布", default=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="发布人",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    published_at = models.DateTimeField("发布时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "通知公告"
        verbose_name_plural = verbose_name
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

