from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def backfill_history(apps, schema_editor):
    Assessment = apps.get_model("assessments", "Assessment")
    AssessmentRevision = apps.get_model("assessments", "AssessmentRevision")
    ReviewRecord = apps.get_model("assessments", "ReviewRecord")
    for assessment in Assessment.objects.all().iterator():
        snapshot = {
            "moral_score": str(assessment.moral_score),
            "moral_reason": assessment.moral_reason,
            "culture_score": str(assessment.culture_score),
            "culture_reason": assessment.culture_reason,
            "health_score": str(assessment.health_score),
            "health_reason": assessment.health_reason,
            "practice_score": str(assessment.practice_score),
            "practice_reason": assessment.practice_reason,
            "other_score": str(assessment.other_score),
            "other_reason": assessment.other_reason,
            "total_score": str(assessment.total_score),
            "material_name": str(assessment.material or ""),
        }
        revision = AssessmentRevision.objects.create(
            assessment=assessment,
            version=1,
            submitted_by_id=assessment.user_id,
            snapshot=snapshot,
        )
        AssessmentRevision.objects.filter(pk=revision.pk).update(created_at=assessment.submitted_at)
        if assessment.status != "pending":
            review = ReviewRecord.objects.create(
                assessment=assessment,
                status=assessment.status,
                comment=assessment.review_comment,
                reviewer_id=assessment.reviewed_by_id,
            )
            ReviewRecord.objects.filter(pk=review.pk).update(
                created_at=assessment.reviewed_at or assessment.updated_at
            )


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("assessments", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="assessment",
            name="archive_reason",
            field=models.CharField(blank=True, max_length=255, verbose_name="作废原因"),
        ),
        migrations.AddField(
            model_name="assessment",
            name="archived_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="作废时间"),
        ),
        migrations.AddField(
            model_name="assessment",
            name="is_archived",
            field=models.BooleanField(default=False, verbose_name="已作废"),
        ),
        migrations.AddField(
            model_name="assessment",
            name="archived_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="archived_assessments",
                to=settings.AUTH_USER_MODEL,
                verbose_name="作废人",
            ),
        ),
        migrations.CreateModel(
            name="AssessmentRevision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("version", models.PositiveIntegerField(verbose_name="版本号")),
                ("snapshot", models.JSONField(default=dict, verbose_name="申请快照")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="提交时间")),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="revisions", to="assessments.assessment", verbose_name="量化申请")),
                ("submitted_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assessment_revisions", to=settings.AUTH_USER_MODEL, verbose_name="提交人")),
            ],
            options={"verbose_name": "申请版本", "verbose_name_plural": "申请版本", "ordering": ["-version"]},
        ),
        migrations.CreateModel(
            name="ReviewRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("pending", "待审核"), ("approved", "已通过"), ("rejected", "已驳回")], max_length=20, verbose_name="审核结果")),
                ("comment", models.TextField(blank=True, verbose_name="审核意见")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="审核时间")),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="review_records", to="assessments.assessment", verbose_name="量化申请")),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assessment_review_records", to=settings.AUTH_USER_MODEL, verbose_name="审核人")),
            ],
            options={"verbose_name": "审核记录", "verbose_name_plural": "审核记录", "ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="assessmentrevision",
            constraint=models.UniqueConstraint(fields=("assessment", "version"), name="unique_assessment_revision_version"),
        ),
        migrations.AlterModelOptions(
            name="assessment",
            options={
                "ordering": ["-updated_at", "user__username"],
                "permissions": [
                    ("view_class_assessments", "可以查看班级量化"),
                    ("review_assessment", "可以审核量化申请"),
                    ("export_assessments", "可以导出量化数据"),
                    ("view_all_assessments", "可以查看全校量化数据"),
                    ("archive_assessment", "可以作废量化申请"),
                ],
                "verbose_name": "量化申请",
                "verbose_name_plural": "量化申请",
            },
        ),
        migrations.RunPython(backfill_history, migrations.RunPython.noop),
    ]
