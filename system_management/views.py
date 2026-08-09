from functools import wraps
from io import BytesIO
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from accounts.models import User
from accounts.services import (
    SCOPE_RANK,
    assignable_scope_choices,
    manageable_departments,
    manageable_users,
)
from assessments.models import Assessment
from notices.models import Notice
from organizations.models import Department

from .forms import (
    DepartmentForm,
    ManagedPasswordResetForm,
    ManagedUserCreateForm,
    ManagedUserUpdateForm,
    NoticeManagementForm,
    RoleForm,
    UserImportForm,
)
from .logging import log_operation
from .models import LoginLog, OperationLog


MANAGEMENT_PERMISSIONS = (
    "accounts.view_user",
    "organizations.view_department",
    "auth.view_group",
    "notices.view_notice",
    "system_management.view_operationlog",
    "system_management.view_loginlog",
    "sessions.view_session",
)


def management_required(view):
    @login_required(login_url="accounts:login")
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_superuser and not any(
            request.user.has_perm(permission) for permission in MANAGEMENT_PERMISSIONS
        ):
            raise PermissionDenied("当前账号没有后台管理权限。")
        return view(request, *args, **kwargs)

    return wrapped


def _page(request, queryset, per_page=20):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


@management_required
def management_home(request):
    users = manageable_users(request.user)
    departments = manageable_departments(request.user)
    assessments = Assessment.objects.filter(user__in=users)
    context = {
        "user_count": users.count(),
        "active_user_count": users.filter(is_active=True).count(),
        "department_count": departments.count(),
        "role_count": Group.objects.count() if request.user.has_perm("auth.view_group") else 0,
        "notice_count": Notice.objects.count(),
        "assessment_count": assessments.count(),
        "recent_users": users.order_by("-date_joined")[:6],
    }
    return render(request, "management/dashboard.html", context)


@management_required
def user_list(request):
    if not request.user.has_perm("accounts.view_user"):
        raise PermissionDenied("当前账号没有查看用户的权限。")
    users = manageable_users(request.user)
    query = request.GET.get("q", "").strip()
    department = request.GET.get("department", "").strip()
    status = request.GET.get("status", "").strip()
    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
        )
    if department.isdigit():
        users = users.filter(department_id=int(department))
    if status in ("active", "disabled"):
        users = users.filter(is_active=status == "active")
    return render(
        request,
        "management/user_list.html",
        {
            "page_obj": _page(request, users),
            "departments": manageable_departments(request.user),
        },
    )


def _excel_response(workbook, filename):
    buffer = BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(filename)}"
    return response


def _style_header(sheet):
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2457C5")
        cell.alignment = Alignment(horizontal="center")


@management_required
def user_import_template(request):
    if not request.user.has_perm("accounts.add_user"):
        raise PermissionDenied("当前账号没有导入用户的权限。")
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "用户导入"
    headers = ("账号", "姓名", "邮箱", "手机", "所属机构", "角色", "数据范围", "状态", "初始密码")
    sheet.append(headers)
    sheet.append(
        (
            "20260001",
            "示例学生",
            "student@example.com",
            "",
            "学校 / 示例学院 / 示例班级",
            "学生",
            "本人/本班",
            "启用",
            "ExamplePass123!",
        )
    )
    _style_header(sheet)
    for column, width in zip("ABCDEFGHI", (18, 16, 28, 18, 40, 26, 18, 12, 24)):
        sheet.column_dimensions[column].width = width
    note = workbook.create_sheet("填写说明")
    note.append(("字段", "说明"))
    note.append(("所属机构", "填写机构完整路径；同名机构必须使用完整路径。"))
    note.append(("角色", "多个角色用中文逗号或英文逗号分隔。"))
    note.append(("数据范围", "可填：本人/本班、本班、本机构及下级、全校；不得超过当前管理员范围。"))
    note.append(("状态", "可填：启用、停用。"))
    note.append(("初始密码", "新增账号必填；更新账号时留空表示不修改密码。"))
    _style_header(note)
    note.column_dimensions["A"].width = 18
    note.column_dimensions["B"].width = 80
    return _excel_response(workbook, "用户导入模板.xlsx")


@management_required
def user_export(request):
    if not request.user.has_perm("accounts.view_user"):
        raise PermissionDenied("当前账号没有导出用户的权限。")
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "用户数据"
    sheet.append(("账号", "姓名", "邮箱", "手机", "所属机构", "角色", "数据范围", "状态"))
    _style_header(sheet)
    for user in manageable_users(request.user):
        sheet.append(
            (
                user.username,
                user.display_name,
                user.email,
                user.phone,
                user.department.full_name if user.department else "未分配",
                "、".join(user.groups.values_list("name", flat=True)),
                user.get_data_scope_display(),
                "启用" if user.is_active else "停用",
            )
        )
    for column, width in zip("ABCDEFGH", (18, 16, 28, 18, 42, 28, 18, 12)):
        sheet.column_dimensions[column].width = width
    log_operation(request, "导出用户", detail="导出当前权限范围内的用户数据")
    return _excel_response(workbook, "用户数据.xlsx")


def _import_lookups(request_user):
    departments = list(manageable_departments(request_user))
    department_by_path = {department.full_name: department for department in departments}
    department_names = {}
    for department in departments:
        department_names.setdefault(department.name, []).append(department)
    allowed_groups = ManagedUserCreateForm(request_user=request_user).fields["groups"].queryset
    group_by_name = {group.name: group for group in allowed_groups}
    scope_by_value = {value: value for value, _ in assignable_scope_choices(request_user)}
    scope_by_value.update({label: value for value, label in assignable_scope_choices(request_user)})
    return department_by_path, department_names, group_by_name, scope_by_value


@management_required
def user_import(request):
    if not request.user.has_perm("accounts.add_user"):
        raise PermissionDenied("当前账号没有导入用户的权限。")
    result_rows = []
    if request.method == "POST":
        form = UserImportForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                workbook = load_workbook(form.cleaned_data["file"], read_only=True, data_only=True)
                sheet = workbook.active
                rows = sheet.iter_rows(values_only=True)
                headers = tuple(str(value or "").strip() for value in next(rows, ()))
                expected = ("账号", "姓名", "邮箱", "手机", "所属机构", "角色", "数据范围", "状态", "初始密码")
                if headers != expected:
                    form.add_error("file", "表头与系统模板不一致，请重新下载模板填写。")
                else:
                    department_paths, department_names, groups, scopes = _import_lookups(request.user)
                    manageable_ids = set(manageable_users(request.user).values_list("pk", flat=True))
                    for row_number, values in enumerate(rows, start=2):
                        values = tuple(values) + (None,) * (len(expected) - len(values))
                        username, name, email, phone, department_value, role_value, scope_value, status_value, password = [
                            str(value).strip() if value is not None else "" for value in values[: len(expected)]
                        ]
                        if not any((username, name, email, phone, department_value, role_value, scope_value, status_value, password)):
                            continue
                        try:
                            if not username:
                                raise ValueError("账号不能为空")
                            candidates = department_names.get(department_value, [])
                            department = department_paths.get(department_value)
                            if not department and len(candidates) == 1:
                                department = candidates[0]
                            if not department:
                                raise ValueError("所属机构不存在、同名不明确或超出管理范围")
                            role_names = [part.strip() for part in role_value.replace("，", ",").split(",") if part.strip()]
                            selected_groups = []
                            for role_name in role_names:
                                if role_name not in groups:
                                    raise ValueError(f"角色“{role_name}”不存在或不可分配")
                                selected_groups.append(groups[role_name])
                            if scope_value not in scopes:
                                raise ValueError("数据范围无效或超过当前管理员范围")
                            if status_value not in ("启用", "停用", "active", "disabled"):
                                raise ValueError("状态只能填写启用或停用")
                            existing = User.objects.filter(username=username).first()
                            if existing and not form.cleaned_data["update_existing"]:
                                raise ValueError("账号已存在；如需更新请勾选更新已存在账号")
                            if existing and existing.pk not in manageable_ids:
                                raise ValueError("该账号超出当前管理员的数据范围")
                            if existing and not _can_edit_user(request, existing):
                                raise ValueError("不能修改权限高于当前账号的用户")
                            if not existing and not password:
                                raise ValueError("新增账号必须填写初始密码")
                            user = existing or User(username=username)
                            if password:
                                validate_password(password, user)
                            with transaction.atomic():
                                user.first_name = name
                                user.email = email
                                user.phone = phone
                                user.department = department
                                user.data_scope = scopes[scope_value]
                                user.is_active = status_value in ("启用", "active")
                                if password:
                                    user.set_password(password)
                                user.save()
                                user.groups.set(selected_groups)
                            result_rows.append({"row": row_number, "username": username, "success": True, "message": "已更新" if existing else "已新增"})
                        except Exception as error:
                            messages_list = getattr(error, "messages", None)
                            result_rows.append({"row": row_number, "username": username, "success": False, "message": "；".join(messages_list) if messages_list else str(error)})
                    success_count = sum(row["success"] for row in result_rows)
                    messages.success(request, f"导入完成：成功 {success_count} 条，失败 {len(result_rows) - success_count} 条。")
                    log_operation(request, "导入用户", detail=f"成功 {success_count} 条，失败 {len(result_rows) - success_count} 条")
            except Exception as error:
                form.add_error("file", f"无法读取 Excel 文件：{error}")
    else:
        form = UserImportForm()
    return render(
        request,
        "management/form.html",
        {
            "form": form,
            "title": "批量导入用户",
            "eyebrow": "USER IMPORT",
            "form_note": "请先下载系统模板；每一行独立校验，错误行不会影响其他正确数据。",
            "multipart": True,
            "submit_label": "开始导入",
            "result_rows": result_rows,
            "extra_action_url": "management:user_import_template",
            "extra_action_label": "下载导入模板",
        },
    )


@management_required
def user_create(request):
    if not request.user.has_perm("accounts.add_user"):
        raise PermissionDenied("当前账号没有新增用户的权限。")
    if request.method == "POST":
        form = ManagedUserCreateForm(request.POST, request_user=request.user)
        if form.is_valid():
            user = form.save()
            log_operation(request, "新增用户", user.username, f"所属机构：{user.department or '未分配'}")
            messages.success(request, f"用户 {user.username} 已创建。")
            return redirect("management:user_list")
    else:
        form = ManagedUserCreateForm(request_user=request.user)
    return render(request, "management/form.html", {"form": form, "title": "新增用户", "eyebrow": "NEW USER"})


def _can_edit_user(request, target):
    if request.user.is_superuser:
        return True
    return not target.is_superuser and SCOPE_RANK[target.data_scope] <= SCOPE_RANK[request.user.data_scope]


@management_required
def user_edit(request, pk):
    if not request.user.has_perm("accounts.change_user"):
        raise PermissionDenied("当前账号没有修改用户的权限。")
    target = get_object_or_404(manageable_users(request.user), pk=pk)
    if not _can_edit_user(request, target):
        return HttpResponseForbidden("只有超级管理员可以编辑超级管理员账号。")
    if request.method == "POST":
        form = ManagedUserUpdateForm(request.POST, instance=target, request_user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            if target == request.user:
                updated.is_active = True
                updated.is_staff = True
            updated.save()
            form.save_m2m()
            log_operation(request, "修改用户", updated.username, "更新用户资料、角色或数据范围")
            messages.success(request, f"用户 {updated.username} 已更新。")
            return redirect("management:user_list")
    else:
        form = ManagedUserUpdateForm(instance=target, request_user=request.user)
    return render(
        request,
        "management/form.html",
        {"form": form, "title": f"编辑用户 · {target.username}", "eyebrow": "EDIT USER"},
    )


@management_required
def user_password(request, pk):
    if not request.user.has_perm("accounts.change_user"):
        raise PermissionDenied("当前账号没有重置密码的权限。")
    target = get_object_or_404(manageable_users(request.user), pk=pk)
    if not _can_edit_user(request, target):
        return HttpResponseForbidden("只有超级管理员可以重置超级管理员密码。")
    if request.method == "POST":
        form = ManagedPasswordResetForm(request.POST, target_user=target)
        if form.is_valid():
            target.set_password(form.cleaned_data["new_password1"])
            target.save(update_fields=("password",))
            log_operation(request, "重置密码", target.username)
            messages.success(request, f"用户 {target.username} 的密码已重置。")
            return redirect("management:user_list")
    else:
        form = ManagedPasswordResetForm(target_user=target)
    return render(
        request,
        "management/form.html",
        {"form": form, "title": f"重置密码 · {target.username}", "eyebrow": "RESET PASSWORD"},
    )


@management_required
def user_toggle(request, pk):
    if not request.user.has_perm("accounts.change_user"):
        raise PermissionDenied("当前账号没有启停用户的权限。")
    if request.method != "POST":
        return redirect("management:user_list")
    target = get_object_or_404(manageable_users(request.user), pk=pk)
    if target == request.user:
        messages.error(request, "不能停用当前登录账号。")
    elif not _can_edit_user(request, target):
        messages.error(request, "只有超级管理员可以修改超级管理员账号。")
    else:
        target.is_active = not target.is_active
        target.save(update_fields=("is_active",))
        log_operation(request, "启停用户", target.username, "启用" if target.is_active else "停用")
        messages.success(request, f"用户 {target.username} 已{'启用' if target.is_active else '停用'}。")
    return redirect("management:user_list")


@management_required
def department_list(request):
    if not request.user.has_perm("organizations.view_department"):
        raise PermissionDenied("当前账号没有查看机构的权限。")
    departments = manageable_departments(request.user).select_related("parent").annotate(user_count=Count("users"))
    return render(request, "management/department_list.html", {"departments": departments})


@management_required
def department_form(request, pk=None):
    required_permission = "organizations.change_department" if pk else "organizations.add_department"
    if not request.user.has_perm(required_permission):
        raise PermissionDenied("当前账号没有保存机构的权限。")
    department = get_object_or_404(manageable_departments(request.user), pk=pk) if pk else None
    if request.method == "POST":
        form = DepartmentForm(request.POST, instance=department, request_user=request.user)
        if form.is_valid():
            saved = form.save()
            log_operation(request, "保存机构", saved.full_name)
            messages.success(request, f"机构 {saved.name} 已保存。")
            return redirect("management:department_list")
    else:
        form = DepartmentForm(instance=department, request_user=request.user)
    return render(
        request,
        "management/form.html",
        {"form": form, "title": "编辑机构" if department else "新增机构", "eyebrow": "ORGANIZATION"},
    )


@management_required
def department_delete(request, pk):
    if not request.user.has_perm("organizations.delete_department"):
        raise PermissionDenied("当前账号没有删除机构的权限。")
    if request.method != "POST":
        return redirect("management:department_list")
    department = get_object_or_404(manageable_departments(request.user), pk=pk)
    if department.children.exists() or department.users.exists():
        messages.error(request, "该机构仍有下级机构或用户，不能删除；可以将其设为停用。")
    else:
        name = department.name
        log_operation(request, "删除机构", department.full_name)
        department.delete()
        messages.success(request, f"机构 {name} 已删除。")
    return redirect("management:department_list")


@management_required
def role_list(request):
    if not request.user.has_perm("auth.view_group"):
        raise PermissionDenied("当前账号没有查看角色的权限。")
    roles = Group.objects.annotate(user_count=Count("user"), permission_count=Count("permissions"))
    return render(request, "management/role_list.html", {"roles": roles})


@management_required
def role_form(request, pk=None):
    required_permission = "auth.change_group" if pk else "auth.add_group"
    if not request.user.has_perm(required_permission):
        raise PermissionDenied("当前账号没有保存角色的权限。")
    role = get_object_or_404(Group, pk=pk) if pk else None
    if request.method == "POST":
        form = RoleForm(request.POST, instance=role, request_user=request.user)
        if form.is_valid():
            saved = form.save()
            log_operation(request, "保存角色", saved.name, f"权限数：{saved.permissions.count()}")
            messages.success(request, f"角色 {saved.name} 已保存。")
            return redirect("management:role_list")
    else:
        form = RoleForm(instance=role, request_user=request.user)
    return render(
        request,
        "management/form.html",
        {
            "form": form,
            "title": "编辑角色" if role else "新增角色",
            "eyebrow": "ROLE & PERMISSIONS",
            "form_note": "角色决定功能权限；用户的数据范围在用户管理中单独设置。",
        },
    )


@management_required
def role_delete(request, pk):
    if not request.user.has_perm("auth.delete_group"):
        raise PermissionDenied("当前账号没有删除角色的权限。")
    if request.method != "POST":
        return redirect("management:role_list")
    role = get_object_or_404(Group, pk=pk)
    if role.user_set.exists():
        messages.error(request, "该角色仍分配给用户，不能删除。")
    else:
        name = role.name
        log_operation(request, "删除角色", name)
        role.delete()
        messages.success(request, f"角色 {name} 已删除。")
    return redirect("management:role_list")


@management_required
def notice_list(request):
    if not request.user.has_perm("notices.view_notice"):
        raise PermissionDenied("当前账号没有查看公告管理的权限。")
    notices = Notice.objects.select_related("author")
    query = request.GET.get("q", "").strip()
    if query:
        notices = notices.filter(Q(title__icontains=query) | Q(content__icontains=query))
    return render(request, "management/notice_list.html", {"page_obj": _page(request, notices)})


@management_required
def notice_form(request, pk=None):
    required_permission = "notices.change_notice" if pk else "notices.add_notice"
    if not request.user.has_perm(required_permission):
        raise PermissionDenied("当前账号没有保存公告的权限。")
    notice = get_object_or_404(Notice, pk=pk) if pk else None
    if request.method == "POST":
        form = NoticeManagementForm(request.POST, instance=notice)
        if form.is_valid():
            saved = form.save(commit=False)
            if not saved.author_id:
                saved.author = request.user
            saved.save()
            log_operation(request, "保存公告", saved.title)
            messages.success(request, f"公告《{saved.title}》已保存。")
            return redirect("management:notice_list")
    else:
        form = NoticeManagementForm(instance=notice)
    return render(
        request,
        "management/form.html",
        {"form": form, "title": "编辑公告" if notice else "发布公告", "eyebrow": "NOTICE"},
    )


@management_required
def notice_delete(request, pk):
    if not request.user.has_perm("notices.delete_notice"):
        raise PermissionDenied("当前账号没有删除公告的权限。")
    if request.method != "POST":
        return redirect("management:notice_list")
    notice = get_object_or_404(Notice, pk=pk)
    title = notice.title
    log_operation(request, "删除公告", title)
    notice.delete()
    messages.success(request, f"公告《{title}》已删除。")
    return redirect("management:notice_list")


@management_required
def operation_log_list(request):
    if not request.user.has_perm("system_management.view_operationlog"):
        raise PermissionDenied("当前账号没有查看操作日志的权限。")
    logs = OperationLog.objects.select_related("actor")
    if not request.user.is_superuser and request.user.data_scope != User.Scope.ALL:
        logs = logs.filter(actor__in=manageable_users(request.user))
    query = request.GET.get("q", "").strip()
    action = request.GET.get("action", "").strip()
    if query:
        logs = logs.filter(
            Q(actor__username__icontains=query)
            | Q(actor__first_name__icontains=query)
            | Q(target__icontains=query)
            | Q(detail__icontains=query)
        )
    if action:
        logs = logs.filter(action=action)
    actions = OperationLog.objects.order_by().values_list("action", flat=True).distinct()
    return render(
        request,
        "management/operation_logs.html",
        {"page_obj": _page(request, logs), "actions": actions},
    )


@management_required
def login_log_list(request):
    if not request.user.has_perm("system_management.view_loginlog"):
        raise PermissionDenied("当前账号没有查看登录日志的权限。")
    logs = LoginLog.objects.select_related("user")
    if not request.user.is_superuser and request.user.data_scope != User.Scope.ALL:
        logs = logs.filter(Q(user__in=manageable_users(request.user)) | Q(user__isnull=True))
    query = request.GET.get("q", "").strip()
    result = request.GET.get("result", "").strip()
    if query:
        logs = logs.filter(Q(username__icontains=query) | Q(ip_address__icontains=query))
    if result in LoginLog.Result.values:
        logs = logs.filter(result=result)
    return render(
        request,
        "management/login_logs.html",
        {"page_obj": _page(request, logs), "result_choices": LoginLog.Result.choices},
    )


@management_required
def online_users(request):
    if not request.user.has_perm("sessions.view_session"):
        raise PermissionDenied("当前账号没有查看在线用户的权限。")
    allowed_users = {str(pk): user for pk, user in manageable_users(request.user).in_bulk().items()}
    sessions = []
    for session in Session.objects.filter(expire_date__gte=timezone.now()).iterator():
        data = session.get_decoded()
        user_id = str(data.get("_auth_user_id", ""))
        user = allowed_users.get(user_id)
        if user:
            sessions.append(
                {
                    "key": session.session_key,
                    "user": user,
                    "expire_date": session.expire_date,
                    "is_current": session.session_key == request.session.session_key,
                }
            )
    return render(request, "management/online_users.html", {"sessions": sessions})


@management_required
def terminate_session(request, session_key):
    if not request.user.has_perm("sessions.delete_session"):
        raise PermissionDenied("当前账号没有强制下线用户的权限。")
    if request.method != "POST":
        return redirect("management:online_users")
    if session_key == request.session.session_key:
        messages.error(request, "不能在这里强制下线当前会话，请使用右上角退出登录。")
        return redirect("management:online_users")
    session = get_object_or_404(Session, session_key=session_key)
    target_id = str(session.get_decoded().get("_auth_user_id", ""))
    allowed_ids = {str(pk) for pk in manageable_users(request.user).values_list("pk", flat=True)}
    if target_id not in allowed_ids:
        raise PermissionDenied("该会话超出当前账号的数据范围。")
    target = User.objects.filter(pk=target_id).first()
    session.delete()
    log_operation(request, "强制下线", target.username if target else target_id)
    messages.success(request, f"用户 {target.display_name if target else target_id} 已被强制下线。")
    return redirect("management:online_users")
