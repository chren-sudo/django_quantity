import getpass
import os
from collections import defaultdict
from decimal import Decimal

import pymysql
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from accounts.roles import configure_group, normalize_role_key, rule_for_role
from assessments.models import Assessment
from notices.models import Notice
from organizations.models import Department


class Command(BaseCommand):
    help = "从旧版若依 MySQL 数据库迁移组织、角色、用户、量化申请和公告"

    def add_arguments(self, parser):
        parser.add_argument("--host", default=os.getenv("LEGACY_MYSQL_HOST", "127.0.0.1"))
        parser.add_argument("--port", type=int, default=int(os.getenv("LEGACY_MYSQL_PORT", "3306")))
        parser.add_argument("--database", default=os.getenv("LEGACY_MYSQL_DATABASE", "ry"))
        parser.add_argument("--user", default=os.getenv("LEGACY_MYSQL_USER", "root"))

    def handle(self, *args, **options):
        password = os.getenv("LEGACY_MYSQL_PASSWORD") or getpass.getpass("旧 MySQL 密码: ")
        try:
            connection = pymysql.connect(
                host=options["host"],
                port=options["port"],
                user=options["user"],
                password=password,
                database=options["database"],
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
            )
        except pymysql.MySQLError as exc:
            raise CommandError(f"无法连接旧数据库：{exc}") from exc

        try:
            with transaction.atomic(), connection.cursor() as cursor:
                summary = {}
                summary["机构"] = self._departments(cursor)
                role_map = self._roles(cursor)
                summary["角色"] = len(role_map)
                summary["用户"] = self._users(cursor, role_map)
                summary["量化申请"] = self._assessments(cursor)
                summary["公告"] = self._notices(cursor)
        finally:
            connection.close()

        result = "，".join(f"{label} {count}" for label, count in summary.items())
        self.stdout.write(self.style.SUCCESS(f"旧数据迁移完成：{result}"))

    def _departments(self, cursor):
        cursor.execute("SELECT * FROM sys_dept WHERE del_flag = '0' ORDER BY parent_id, order_num, dept_id")
        rows = cursor.fetchall()
        for row in rows:
            Department.objects.update_or_create(
                legacy_id=row["dept_id"],
                defaults={
                    "name": row["dept_name"],
                    "order": row["order_num"] or 0,
                    "leader": row["leader"] or "",
                    "phone": row["phone"] or "",
                    "email": row["email"] or "",
                    "is_active": row["status"] == "0",
                },
            )
        for row in rows:
            department = Department.objects.get(legacy_id=row["dept_id"])
            parent_id = row["parent_id"]
            department.parent = Department.objects.filter(legacy_id=parent_id).first() if parent_id else None
            department.save(update_fields=("parent",))
        return len(rows)

    def _roles(self, cursor):
        cursor.execute("SELECT role_id, role_name, role_key FROM sys_role WHERE del_flag = '0'")
        role_map = {}
        for row in cursor.fetchall():
            role_key = normalize_role_key(row["role_key"])
            group, _ = Group.objects.get_or_create(name=(row["role_name"] or role_key).strip())
            configure_group(group, role_key)
            role_map[row["role_id"]] = {"group": group, "key": role_key}
        return role_map

    def _users(self, cursor, role_map):
        cursor.execute("SELECT * FROM sys_user WHERE del_flag = '0'")
        rows = cursor.fetchall()
        cursor.execute("SELECT user_id, role_id FROM sys_user_role")
        user_roles = defaultdict(list)
        for relation in cursor.fetchall():
            if relation["role_id"] in role_map:
                user_roles[relation["user_id"]].append(role_map[relation["role_id"]])
        gender_map = {"0": "male", "1": "female", "2": "unknown"}
        scope_rank = {"self": 0, "class": 1, "department": 2, "all": 3}
        for row in rows:
            roles = user_roles[row["user_id"]]
            rules = [rule_for_role(role["key"]) for role in roles]
            scope = max((rule.get("scope", "self") for rule in rules), key=scope_rank.get, default="self")
            superuser = any(rule.get("superuser", False) for rule in rules)
            staff = superuser or any(rule.get("staff", False) for rule in rules)
            user, _ = User.objects.update_or_create(
                username=str(row["user_name"]),
                defaults={
                    "legacy_id": row["user_id"],
                    "first_name": row["nick_name"] or "",
                    "email": row["email"] or "",
                    "phone": row["phonenumber"] or "",
                    "gender": gender_map.get(str(row["sex"]), "unknown"),
                    "avatar": row["avatar"] or "",
                    "department": Department.objects.filter(legacy_id=row["dept_id"]).first(),
                    "data_scope": scope,
                    "legacy_remark": row["remark"] or "",
                    "is_active": row["status"] == "0",
                    "is_staff": staff,
                    "is_superuser": superuser,
                },
            )
            legacy_password = row["password"] or ""
            if legacy_password.startswith(("$2a$", "$2b$", "$2y$")):
                user.password = f"legacy_bcrypt${legacy_password}"
            elif not user.has_usable_password():
                user.set_unusable_password()
            user.save(update_fields=("password",))
            user.groups.set([role["group"] for role in roles])
        return len(rows)

    def _assessments(self, cursor):
        cursor.execute("SELECT * FROM sys_role_item")
        rows = cursor.fetchall()
        status_map = {1: Assessment.Status.APPROVED, 2: Assessment.Status.REJECTED}
        imported = 0
        for row in rows:
            user = User.objects.filter(username=str(row["user_name"])).first()
            if not user:
                self.stderr.write(f"跳过量化记录 {row['useritem_id']}：找不到用户 {row['user_name']}")
                continue
            Assessment.objects.update_or_create(
                user=user,
                defaults={
                    "legacy_id": row["useritem_id"],
                    "moral_score": Decimal(str(row["sxddsz"] or 0)),
                    "moral_reason": row["sxddsz_reason"] or "无",
                    "culture_score": Decimal(str(row["kxwh"] or 0)),
                    "culture_reason": row["kxwh_reason"] or "无",
                    "health_score": Decimal(str(row["sxszjk"] or 0)),
                    "health_reason": row["sxszjk_reason"] or "无",
                    "practice_score": Decimal(str(row["sjnlysztg"] or 0)),
                    "practice_reason": row["sjnlysztg_reason"] or "无",
                    "other_score": Decimal(str(row["other"] or 0)),
                    "other_reason": row["other_reason"] or "无",
                    "status": status_map.get(row["exam"], Assessment.Status.PENDING),
                    "review_comment": row["exam_reason"] or "",
                    "legacy_material_url": row["material"] or "",
                },
            )
            imported += 1
        return imported

    def _notices(self, cursor):
        cursor.execute("SELECT * FROM sys_notice")
        rows = cursor.fetchall()
        for row in rows:
            Notice.objects.update_or_create(
                legacy_id=row["notice_id"],
                defaults={
                    "title": row["notice_title"],
                    "content": row["notice_content"] or "",
                    "notice_type": "notice" if str(row["notice_type"]) == "1" else "announcement",
                    "is_active": str(row["status"]) == "0",
                    "author": User.objects.filter(username=row["create_by"]).first(),
                },
            )
        return len(rows)

