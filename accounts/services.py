from django.db.models import QuerySet

from organizations.models import Department

from .models import User


SCOPE_RANK = {
    User.Scope.SELF: 0,
    User.Scope.CLASS: 1,
    User.Scope.DEPARTMENT: 2,
    User.Scope.ALL: 3,
}


def visible_department_ids(user) -> list[int]:
    if user.is_superuser or user.data_scope == User.Scope.ALL:
        return list(Department.objects.values_list("id", flat=True))
    if not user.department_id:
        return []
    if user.data_scope == User.Scope.DEPARTMENT:
        return user.department.descendant_ids()
    return [user.department_id]


def manageable_departments(user) -> QuerySet:
    return Department.objects.filter(id__in=visible_department_ids(user))


def manageable_users(user) -> QuerySet:
    queryset = User.objects.select_related("department").prefetch_related("groups")
    if user.is_superuser or user.data_scope == User.Scope.ALL:
        return queryset
    if user.data_scope == User.Scope.SELF or not user.department_id:
        return queryset.filter(pk=user.pk)
    return queryset.filter(department_id__in=visible_department_ids(user))


def assignable_scope_choices(user):
    if user.is_superuser:
        return User.Scope.choices
    ceiling = SCOPE_RANK.get(user.data_scope, 0)
    return [(value, label) for value, label in User.Scope.choices if SCOPE_RANK[value] <= ceiling]

