from io import BytesIO

from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import Workbook

from accounts.models import User
from notices.models import Notice
from organizations.models import Department
from system_management.models import LoginLog, OperationLog


class EmbeddedManagementTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="测试学院")
        self.admin = User.objects.create_superuser(
            username="manager", password="AdminPass123!", first_name="管理员"
        )
        self.student = User.objects.create_user(
            username="student",
            password="StudentPass123!",
            first_name="学生",
            department=self.department,
        )

    def test_non_staff_user_cannot_open_management(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("management:home"))
        self.assertEqual(response.status_code, 403)

    def test_staff_user_can_open_all_management_lists(self):
        self.client.force_login(self.admin)
        for name in (
            "management:home",
            "management:user_list",
            "management:department_list",
            "management:role_list",
            "management:notice_list",
        ):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_admin_can_export_users(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("management:user_export"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"PK"))
        self.assertTrue(OperationLog.objects.filter(action="导出用户").exists())

    def test_admin_can_import_users_from_template_columns(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(("账号", "姓名", "邮箱", "手机", "所属机构", "角色", "数据范围", "状态", "初始密码"))
        sheet.append(("imported", "导入学生", "", "", self.department.full_name, "", "本人/本班", "启用", "ImportPass123!"))
        buffer = BytesIO()
        workbook.save(buffer)
        upload = SimpleUploadedFile(
            "users.xlsx",
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("management:user_import"), {"file": upload})
        self.assertEqual(response.status_code, 200)
        imported = User.objects.get(username="imported")
        self.assertTrue(imported.check_password("ImportPass123!"))
        self.assertEqual(imported.department, self.department)

    def test_department_scoped_manager_cannot_see_outside_users(self):
        other_department = Department.objects.create(name="其他学院")
        outsider = User.objects.create_user(
            username="outsider", password="Password123!", department=other_department
        )
        manager = User.objects.create_user(
            username="college_manager",
            password="Password123!",
            department=self.department,
            data_scope=User.Scope.DEPARTMENT,
        )
        manager.user_permissions.add(Permission.objects.get(codename="view_user"))
        self.client.force_login(manager)
        response = self.client.get(reverse("management:user_list"))
        self.assertContains(response, self.student.username)
        self.assertNotContains(response, outsider.username)

    def test_login_signal_creates_audit_record(self):
        self.client.logout()
        self.assertTrue(self.client.login(username="student", password="StudentPass123!"))
        self.assertTrue(
            LoginLog.objects.filter(username="student", result=LoginLog.Result.SUCCESS).exists()
        )

    def test_admin_can_create_user(self):
        self.client.force_login(self.admin)
        role = Group.objects.create(name="测试角色")
        response = self.client.post(
            reverse("management:user_create"),
            {
                "username": "new_student",
                "first_name": "新同学",
                "email": "new@example.com",
                "phone": "",
                "gender": "unknown",
                "department": self.department.pk,
                "data_scope": User.Scope.SELF,
                "groups": [role.pk],
                "is_active": "on",
                "password1": "NewStudentPass123!",
                "password2": "NewStudentPass123!",
            },
        )
        self.assertRedirects(response, reverse("management:user_list"))
        created = User.objects.get(username="new_student")
        self.assertTrue(created.check_password("NewStudentPass123!"))
        self.assertEqual(list(created.groups.all()), [role])

    def test_admin_cannot_disable_current_account(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("management:user_toggle", args=[self.admin.pk]))
        self.assertRedirects(response, reverse("management:user_list"))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_notice_is_created_with_current_admin_as_author(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("management:notice_create"),
            {
                "title": "测试公告",
                "notice_type": "notice",
                "content": "测试内容",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, reverse("management:notice_list"))
        self.assertEqual(Notice.objects.get(title="测试公告").author, self.admin)
