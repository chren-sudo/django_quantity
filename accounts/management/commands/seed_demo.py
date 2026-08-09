from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from accounts.models import User
from accounts.roles import configure_group
from assessments.models import Assessment
from notices.models import Notice
from organizations.models import Department


class Command(BaseCommand):
    help = "创建本地验收使用的管理员、审核员和学生账号"

    def handle(self, *args, **options):
        school, _ = Department.objects.get_or_create(
            legacy_id=-100, defaults={"name": "演示大学", "order": 0}
        )
        college, _ = Department.objects.get_or_create(
            legacy_id=-101,
            defaults={"name": "信息工程学院", "parent": school, "order": 1},
        )
        demo_class, _ = Department.objects.get_or_create(
            legacy_id=-200,
            defaults={"name": "2026计算机科学与技术", "parent": college, "order": 1},
        )

        groups = {}
        for name, key in (("学校管理员", "school"), ("班主任", "headmaster"), ("学生", "classcommittee")):
            group, _ = Group.objects.get_or_create(name=name)
            configure_group(group, key)
            groups[key] = group

        admin = self._user("demo_admin", "系统管理员", "Admin123!", school, "all")
        admin.is_staff = admin.is_superuser = True
        admin.save(update_fields=("is_staff", "is_superuser"))
        reviewer = self._user("demo_reviewer", "张老师", "Review123!", demo_class, "class")
        reviewer.groups.set([groups["headmaster"]])
        student = self._user("demo_student", "李同学", "Student123!", demo_class, "self")
        student.groups.set([groups["classcommittee"]])

        Assessment.objects.get_or_create(
            user=student,
            defaults={
                "moral_score": 3,
                "moral_reason": "担任学习委员并参加志愿服务。",
                "culture_score": 56,
                "culture_reason": "上学年平均绩点 3.2，按规定折算。",
                "health_score": 5,
                "health_reason": "完成体育课程并参加校运会。",
                "practice_score": 6,
                "practice_reason": "通过英语四级并参加创新训练项目。",
                "other_score": 2,
                "other_reason": "参加校级学生社团。",
            },
        )
        Notice.objects.get_or_create(
            title="2026 学年综合素质测评工作开始",
            defaults={
                "content": "请同学们按要求填写各项分数，并上传真实、有效的支撑材料。",
                "notice_type": "notice",
                "author": admin,
            },
        )
        self.stdout.write(self.style.SUCCESS("演示账号已就绪：demo_admin / demo_reviewer / demo_student"))

    def _user(self, username, name, password, department, scope):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"first_name": name, "department": department, "data_scope": scope},
        )
        user.first_name = name
        user.department = department
        user.data_scope = scope
        if created or not user.check_password(password):
            user.set_password(password)
        user.is_active = True
        user.save()
        return user
