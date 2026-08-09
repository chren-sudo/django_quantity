from django.contrib.auth.models import Group, Permission
from django.db.models import Q


ROLE_RULES = {
    "admin": {"scope": "all", "permissions": "all", "staff": True, "superuser": True},
    "school": {
        "scope": "all",
        "permissions": (
            ("accounts", "view_user"), ("accounts", "add_user"),
            ("accounts", "change_user"), ("accounts", "delete_user"),
            ("organizations", "view_department"), ("organizations", "add_department"),
            ("organizations", "change_department"), ("organizations", "delete_department"),
            ("assessments", "view_class_assessments"), ("assessments", "review_assessment"),
            ("assessments", "export_assessments"), ("assessments", "view_all_assessments"),
            ("assessments", "archive_assessment"),
            ("notices", "view_notice"), ("notices", "add_notice"),
            ("notices", "change_notice"), ("notices", "delete_notice"),
            ("auth", "view_group"), ("auth", "add_group"), ("auth", "change_group"),
            ("system_management", "view_operationlog"),
            ("system_management", "view_loginlog"),
            ("sessions", "view_session"), ("sessions", "delete_session"),
        ),
    },
    "college": {
        "scope": "department",
        "permissions": (
            ("accounts", "view_user"), ("accounts", "add_user"), ("accounts", "change_user"),
            ("organizations", "view_department"), ("organizations", "add_department"),
            ("organizations", "change_department"),
            ("assessments", "view_class_assessments"), ("assessments", "review_assessment"),
            ("assessments", "export_assessments"),
            ("assessments", "archive_assessment"),
        ),
    },
    "headmaster": {
        "scope": "class",
        "permissions": (
            ("accounts", "view_user"), ("accounts", "change_user"),
            ("assessments", "view_class_assessments"), ("assessments", "review_assessment"),
            ("assessments", "export_assessments"),
        ),
    },
    "classcommittee": {
        "scope": "self",
        "permissions": (("assessments", "view_class_assessments"),),
    },
    "ClassCommittee": {
        "scope": "class",
        "permissions": (
            ("assessments", "view_class_assessments"),
            ("assessments", "review_assessment"),
        ),
    },
    "admin2": {"scope": "all", "permissions": "all", "staff": True},
    "TEST": {"scope": "self", "permissions": ()},
}


def normalize_role_key(value):
    return (value or "").strip()


def rule_for_role(role_key):
    return ROLE_RULES.get(normalize_role_key(role_key), {"scope": "self", "permissions": ()})


def configure_group(group: Group, role_key: str):
    rule = rule_for_role(role_key)
    permission_names = rule.get("permissions", ())
    if permission_names == "all":
        permissions = Permission.objects.filter(
            content_type__app_label__in=(
                "accounts", "organizations", "assessments", "notices", "auth", "sessions",
                "system_management",
            )
        )
    else:
        query = Q(pk__in=[])
        for app_label, codename in permission_names:
            query |= Q(content_type__app_label=app_label, codename=codename)
        permissions = Permission.objects.filter(query)
    group.permissions.set(permissions)
    return rule
