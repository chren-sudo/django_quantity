from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Scope(models.TextChoices):
        SELF = "self", "本人/本班"
        CLASS = "class", "本班"
        DEPARTMENT = "department", "本机构及下级"
        ALL = "all", "全校"

    legacy_id = models.BigIntegerField("原系统编号", unique=True, null=True, blank=True)
    department = models.ForeignKey(
        "organizations.Department",
        verbose_name="所属机构",
        null=True,
        blank=True,
        related_name="users",
        on_delete=models.SET_NULL,
    )
    phone = models.CharField("手机号码", max_length=20, blank=True)
    gender = models.CharField(
        "性别",
        max_length=10,
        choices=(("male", "男"), ("female", "女"), ("unknown", "未知")),
        default="unknown",
    )
    avatar = models.CharField("头像地址", max_length=255, blank=True)
    data_scope = models.CharField(
        "数据范围", max_length=20, choices=Scope.choices, default=Scope.SELF
    )
    legacy_remark = models.TextField("原系统备注", blank=True)

    class Meta:
        verbose_name = "用户"
        verbose_name_plural = verbose_name
        ordering = ["username"]

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def __str__(self):
        return f"{self.username}（{self.display_name}）"

