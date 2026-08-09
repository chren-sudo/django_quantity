from decimal import Decimal
from tempfile import TemporaryDirectory

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Department

from .forms import AssessmentForm
from .models import Assessment, AssessmentRevision, ReviewRecord
from .services import visible_assessments


def assessment_data(**overrides):
    data = {
        "moral_score": 2,
        "moral_reason": "思想道德说明",
        "culture_score": 50,
        "culture_reason": "科学文化说明",
        "health_score": 4,
        "health_reason": "身心健康说明",
        "practice_score": 5,
        "practice_reason": "实践创新说明",
        "other_score": 3,
        "other_reason": "其他说明",
    }
    data.update(overrides)
    return data


class AssessmentModelTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="2026 级一班")
        self.user = User.objects.create_user(
            username="20260001", password="Password123!", department=self.department
        )

    def test_total_is_calculated_on_server(self):
        assessment = Assessment.objects.create(user=self.user, **assessment_data())
        self.assertEqual(assessment.total_score, Decimal("64.00"))

    def test_score_cannot_exceed_category_limit(self):
        with self.assertRaises(ValidationError):
            Assessment.objects.create(user=self.user, **assessment_data(moral_score=11))

    def test_score_inputs_increase_by_one(self):
        form = AssessmentForm()
        for field_name in (
            "moral_score",
            "culture_score",
            "health_score",
            "practice_score",
            "other_score",
        ):
            self.assertEqual(form.fields[field_name].widget.attrs["step"], "1")

    def test_fractional_scores_are_rejected(self):
        form = AssessmentForm(assessment_data(moral_score="5.02"))
        self.assertFalse(form.is_valid())
        self.assertIn("分数必须按整数填写", form.errors["moral_score"][0])

    def test_locked_application_disables_all_fields(self):
        form = AssessmentForm(locked=True)
        self.assertTrue(all(field.disabled for field in form.fields.values()))

    def test_material_widget_uses_custom_file_card(self):
        form = AssessmentForm()
        self.assertEqual(
            form.fields["material"].widget.attrs["class"], "material-file-input"
        )


class AssessmentAccessTests(TestCase):
    def setUp(self):
        school = Department.objects.create(name="学校")
        college = Department.objects.create(name="学院", parent=school)
        self.class_a = Department.objects.create(name="一班", parent=college)
        self.class_b = Department.objects.create(name="二班", parent=college)
        self.student_a = User.objects.create_user(
            username="student_a", password="Password123!", department=self.class_a
        )
        self.student_b = User.objects.create_user(
            username="student_b", password="Password123!", department=self.class_b
        )
        self.item_a = Assessment.objects.create(user=self.student_a, **assessment_data())
        self.item_b = Assessment.objects.create(user=self.student_b, **assessment_data())
        self.reviewer = User.objects.create_user(
            username="reviewer",
            password="Password123!",
            department=self.class_a,
            data_scope=User.Scope.CLASS,
        )
        self.reviewer.user_permissions.add(
            Permission.objects.get(codename="review_assessment")
        )
        self.student_a.user_permissions.add(
            Permission.objects.get(codename="view_class_assessments")
        )

    def test_student_only_sees_same_class(self):
        visible = visible_assessments(self.student_a)
        self.assertQuerySetEqual(visible, [self.item_a])

    def test_class_list_renders_full_width_expandable_details(self):
        self.client.force_login(self.student_a)
        response = self.client.get(reverse("assessments:class_list"))
        self.assertContains(response, f'assessment-detail-{self.item_a.pk}')
        self.assertContains(response, "思想道德说明")
        self.assertContains(response, "实践创新说明")

    def test_existing_material_renders_as_file_card_and_can_be_cleared(self):
        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            self.item_a.material.save(
                "获奖证明.pdf",
                SimpleUploadedFile("获奖证明.pdf", b"test", content_type="application/pdf"),
                save=True,
            )
            self.item_a.status = Assessment.Status.APPROVED
            self.item_a.save()
            self.client.force_login(self.student_a)
            response = self.client.get(reverse("assessments:mine"))
            self.assertContains(response, "current-material")
            self.assertContains(response, "获奖证明.pdf")
            self.assertContains(response, "材料已锁定")

            self.item_a.status = Assessment.Status.PENDING
            self.item_a.save()
            response = self.client.get(reverse("assessments:mine"))
            self.assertContains(response, "选择新文件替换")
            form_data = assessment_data(clear_material="on")
            form = AssessmentForm(form_data, instance=self.item_a)
            self.assertTrue(form.is_valid(), form.errors)
            saved = form.save()
            self.assertFalse(saved.material)

    def test_reviewer_cannot_review_another_class(self):
        self.client.force_login(self.reviewer)
        response = self.client.get(reverse("assessments:review", args=[self.item_b.pk]))
        self.assertEqual(response.status_code, 404)

    def test_review_changes_status_and_records_reviewer(self):
        self.client.force_login(self.reviewer)
        response = self.client.post(
            reverse("assessments:review", args=[self.item_a.pk]),
            {"status": Assessment.Status.APPROVED, "review_comment": "材料有效"},
        )
        self.assertRedirects(response, reverse("assessments:review_list"))
        self.item_a.refresh_from_db()
        self.assertEqual(self.item_a.status, Assessment.Status.APPROVED)
        self.assertEqual(self.item_a.reviewed_by, self.reviewer)
        self.assertTrue(
            ReviewRecord.objects.filter(
                assessment=self.item_a,
                reviewer=self.reviewer,
                comment="材料有效",
            ).exists()
        )

    def test_review_requires_a_comment(self):
        self.client.force_login(self.reviewer)
        response = self.client.post(
            reverse("assessments:review", args=[self.item_a.pk]),
            {"status": Assessment.Status.APPROVED, "review_comment": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "必须填写审核意见")

    def test_submission_creates_a_new_revision(self):
        self.client.force_login(self.student_a)
        response = self.client.post(reverse("assessments:mine"), assessment_data())
        self.assertRedirects(response, reverse("assessments:mine"))
        revision = AssessmentRevision.objects.get(assessment=self.item_a)
        self.assertEqual(revision.version, 1)
        self.assertEqual(revision.snapshot["total_score"], "64.00")

    def test_batch_review_creates_history(self):
        self.client.force_login(self.reviewer)
        response = self.client.post(
            reverse("assessments:batch_review"),
            {
                "selected": [self.item_a.pk],
                "status": Assessment.Status.REJECTED,
                "review_comment": "批量核验不通过",
            },
        )
        self.assertRedirects(response, reverse("assessments:review_list"))
        self.item_a.refresh_from_db()
        self.assertEqual(self.item_a.status, Assessment.Status.REJECTED)
        self.assertTrue(
            ReviewRecord.objects.filter(assessment=self.item_a, comment="批量核验不通过").exists()
        )

    def test_archive_hides_assessment_without_deleting_it(self):
        self.reviewer.user_permissions.add(Permission.objects.get(codename="archive_assessment"))
        self.client.force_login(self.reviewer)
        response = self.client.post(
            reverse("assessments:archive", args=[self.item_a.pk]),
            {"archive_reason": "重复申请"},
        )
        self.assertRedirects(response, reverse("assessments:review_list"))
        self.item_a.refresh_from_db()
        self.assertTrue(self.item_a.is_archived)
        self.assertEqual(self.item_a.archive_reason, "重复申请")
        self.assertFalse(visible_assessments(self.reviewer).filter(pk=self.item_a.pk).exists())

    def test_reports_only_include_visible_scope(self):
        self.reviewer.user_permissions.add(
            Permission.objects.get(codename="view_class_assessments")
        )
        self.client.force_login(self.reviewer)
        response = self.client.get(reverse("assessments:reports"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["summary"]["total"], 1)

    def test_approved_application_is_locked(self):
        self.item_a.status = Assessment.Status.APPROVED
        self.item_a.save()
        self.client.force_login(self.student_a)
        response = self.client.post(reverse("assessments:mine"), assessment_data())
        self.assertEqual(response.status_code, 403)

    def test_excel_export_generates_a_workbook(self):
        self.reviewer.user_permissions.add(
            Permission.objects.get(codename="export_assessments")
        )
        self.client.force_login(self.reviewer)
        response = self.client.get(reverse("assessments:export"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertTrue(response.content.startswith(b"PK"))
