from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from accounts.models import User
from accounts.roles import configure_group


ROLE_NAME_MAP = {
    "超级管理员": "admin",
    "学校管理员": "school",
    "院系管理员": "college",
    "班主任": "headmaster",
    "学生": "classcommittee",
    "班委": "ClassCommittee",
    "管理员2": "admin2",
    "TEST": "TEST",
}


class Command(BaseCommand):
    help = "按照 Django 版角色规则同步现有角色的功能权限和用户数据范围。"

    def handle(self, *args, **options):
        synchronized = 0
        for role_name, role_key in ROLE_NAME_MAP.items():
            group = Group.objects.filter(name=role_name).first()
            if not group:
                continue
            rule = configure_group(group, role_key)
            for user in group.user_set.all():
                user.data_scope = rule.get("scope", User.Scope.SELF)
                if rule.get("staff"):
                    user.is_staff = True
                if rule.get("superuser"):
                    user.is_staff = True
                    user.is_superuser = True
                user.save(update_fields=("data_scope", "is_staff", "is_superuser"))
            synchronized += 1
            self.stdout.write(f"已同步：{role_name}（{group.permissions.count()} 项权限）")
        self.stdout.write(self.style.SUCCESS(f"角色权限同步完成，共 {synchronized} 个角色。"))
