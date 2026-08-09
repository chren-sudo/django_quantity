from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def material_upload_path(instance, filename):
    safe_name = Path(filename).name
    return f"assessment_materials/{instance.user.username}/{safe_name}"


class Assessment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已驳回"

    legacy_id = models.BigIntegerField("原系统编号", unique=True, null=True, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="申请人",
        related_name="assessment",
        on_delete=models.CASCADE,
    )
    moral_score = models.DecimalField(
        "思想道德素质",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    moral_reason = models.TextField("思想道德素质理由")
    culture_score = models.DecimalField(
        "科学文化",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(70)],
    )
    culture_reason = models.TextField("科学文化理由")
    health_score = models.DecimalField(
        "身心素质健康",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    health_reason = models.TextField("身心素质健康理由")
    practice_score = models.DecimalField(
        "实践能力与创新素质",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    practice_reason = models.TextField("实践能力与创新素质理由")
    other_score = models.DecimalField(
        "其他加分项",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(15)],
    )
    other_reason = models.TextField("其他加分理由")
    total_score = models.DecimalField("总分", max_digits=6, decimal_places=2, default=0)
    material = models.FileField("支撑材料", upload_to=material_upload_path, blank=True)
    legacy_material_url = models.TextField("原材料地址", blank=True)
    status = models.CharField(
        "审核状态", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    review_comment = models.TextField("审核意见", blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="审核人",
        null=True,
        blank=True,
        related_name="reviewed_assessments",
        on_delete=models.SET_NULL,
    )
    reviewed_at = models.DateTimeField("审核时间", null=True, blank=True)
    is_archived = models.BooleanField("已作废", default=False)
    archived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="作废人",
        null=True,
        blank=True,
        related_name="archived_assessments",
        on_delete=models.SET_NULL,
    )
    archived_at = models.DateTimeField("作废时间", null=True, blank=True)
    archive_reason = models.CharField("作废原因", max_length=255, blank=True)
    submitted_at = models.DateTimeField("提交时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "量化申请"
        verbose_name_plural = verbose_name
        ordering = ["-updated_at", "user__username"]
        permissions = [
            ("view_class_assessments", "可以查看班级量化"),
            ("review_assessment", "可以审核量化申请"),
            ("export_assessments", "可以导出量化数据"),
            ("view_all_assessments", "可以查看全校量化数据"),
            ("archive_assessment", "可以作废量化申请"),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.total_score}分"

    @property
    def material_filename(self):
        return Path(self.material.name).name if self.material else ""

    def calculate_total(self):
        values = (
            self.moral_score,
            self.culture_score,
            self.health_score,
            self.practice_score,
            self.other_score,
        )
        return sum((Decimal(value or 0) for value in values), Decimal("0.00"))

    def snapshot(self):
        return {
            "moral_score": str(self.moral_score),
            "moral_reason": self.moral_reason,
            "culture_score": str(self.culture_score),
            "culture_reason": self.culture_reason,
            "health_score": str(self.health_score),
            "health_reason": self.health_reason,
            "practice_score": str(self.practice_score),
            "practice_reason": self.practice_reason,
            "other_score": str(self.other_score),
            "other_reason": self.other_reason,
            "total_score": str(self.total_score),
            "material_name": self.material.name if self.material else "",
        }

    def save(self, *args, **kwargs):
        self.total_score = self.calculate_total()
        self.full_clean()
        return super().save(*args, **kwargs)


class AssessmentRevision(models.Model):
    assessment = models.ForeignKey(
        Assessment, verbose_name="量化申请", related_name="revisions", on_delete=models.CASCADE
    )
    version = models.PositiveIntegerField("版本号")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="提交人",
        null=True,
        blank=True,
        related_name="assessment_revisions",
        on_delete=models.SET_NULL,
    )
    snapshot = models.JSONField("申请快照", default=dict)
    created_at = models.DateTimeField("提交时间", auto_now_add=True)

    class Meta:
        verbose_name = "申请版本"
        verbose_name_plural = verbose_name
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=("assessment", "version"), name="unique_assessment_revision_version"
            )
        ]

    def __str__(self):
        return f"{self.assessment} · 第 {self.version} 版"


class ReviewRecord(models.Model):
    assessment = models.ForeignKey(
        Assessment, verbose_name="量化申请", related_name="review_records", on_delete=models.CASCADE
    )
    status = models.CharField("审核结果", max_length=20, choices=Assessment.Status.choices)
    comment = models.TextField("审核意见", blank=True)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="审核人",
        null=True,
        blank=True,
        related_name="assessment_review_records",
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField("审核时间", auto_now_add=True)

    class Meta:
        verbose_name = "审核记录"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.assessment} · {self.get_status_display()}"
