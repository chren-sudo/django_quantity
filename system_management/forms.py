from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import User
from accounts.services import assignable_scope_choices, manageable_departments
from notices.models import Notice
from organizations.models import Department


class StyledFormMixin:
    def apply_styles(self):
        for field in self.fields.values():
            if isinstance(field.widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                continue
            field.widget.attrs.setdefault(
                "class", "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            )


class ManagedUserCreateForm(StyledFormMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "first_name",
            "email",
            "phone",
            "gender",
            "department",
            "data_scope",
            "groups",
            "is_active",
            "is_staff",
        )
        labels = {"first_name": "姓名"}
        widgets = {"groups": forms.CheckboxSelectMultiple(attrs={"class": "check-grid"})}

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not request_user or not request_user.is_superuser:
            self.fields.pop("is_staff", None)
        if request_user:
            self.fields["department"].queryset = manageable_departments(request_user)
            if not request_user.is_superuser:
                self.fields["department"].required = True
            self.fields["data_scope"].choices = assignable_scope_choices(request_user)
            if not request_user.is_superuser:
                own_permissions = request_user.get_all_permissions()
                allowed_groups = []
                for group in Group.objects.prefetch_related("permissions__content_type"):
                    group_permissions = {
                        f"{permission.content_type.app_label}.{permission.codename}"
                        for permission in group.permissions.all()
                    }
                    if group_permissions.issubset(own_permissions):
                        allowed_groups.append(group.pk)
                self.fields["groups"].queryset = Group.objects.filter(pk__in=allowed_groups)
        self.apply_styles()


class ManagedUserUpdateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "email",
            "phone",
            "gender",
            "department",
            "data_scope",
            "groups",
            "is_active",
            "is_staff",
        )
        labels = {"first_name": "姓名"}
        widgets = {"groups": forms.CheckboxSelectMultiple(attrs={"class": "check-grid"})}

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not request_user or not request_user.is_superuser:
            self.fields.pop("is_staff", None)
        if request_user:
            self.fields["department"].queryset = manageable_departments(request_user)
            if not request_user.is_superuser:
                self.fields["department"].required = True
            self.fields["data_scope"].choices = assignable_scope_choices(request_user)
            if not request_user.is_superuser:
                own_permissions = request_user.get_all_permissions()
                allowed_groups = []
                for group in Group.objects.prefetch_related("permissions__content_type"):
                    group_permissions = {
                        f"{permission.content_type.app_label}.{permission.codename}"
                        for permission in group.permissions.all()
                    }
                    if group_permissions.issubset(own_permissions):
                        allowed_groups.append(group.pk)
                self.fields["groups"].queryset = Group.objects.filter(pk__in=allowed_groups)
        self.apply_styles()


class ManagedPasswordResetForm(StyledFormMixin, forms.Form):
    new_password1 = forms.CharField(label="新密码", widget=forms.PasswordInput)
    new_password2 = forms.CharField(label="确认新密码", widget=forms.PasswordInput)

    def __init__(self, *args, target_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.target_user = target_user
        self.apply_styles()

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("new_password1")
        if password and password != cleaned.get("new_password2"):
            self.add_error("new_password2", "两次输入的密码不一致。")
        if password:
            try:
                validate_password(password, self.target_user)
            except ValidationError as error:
                self.add_error("new_password1", error)
        return cleaned


class UserImportForm(StyledFormMixin, forms.Form):
    file = forms.FileField(label="Excel 文件", help_text="请上传系统模板填写的 .xlsx 文件。")
    update_existing = forms.BooleanField(
        label="更新已存在账号", required=False, help_text="不勾选时，重复账号会被跳过并列入失败明细。"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_styles()

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".xlsx"):
            raise forms.ValidationError("仅支持 .xlsx 格式的用户导入文件。")
        if uploaded.size > 5 * 1024 * 1024:
            raise forms.ValidationError("用户导入文件不能超过 5MB。")
        return uploaded


class DepartmentForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ("name", "parent", "order", "leader", "phone", "email", "is_active")

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        parent_queryset = manageable_departments(request_user) if request_user else Department.objects.all()
        if self.instance.pk:
            parent_queryset = parent_queryset.exclude(pk=self.instance.pk)
            if self.instance.parent_id:
                parent_queryset = Department.objects.filter(
                    pk__in=list(parent_queryset.values_list("pk", flat=True)) + [self.instance.parent_id]
                )
        self.fields["parent"].queryset = parent_queryset
        if request_user and not request_user.is_superuser and request_user.data_scope != User.Scope.ALL:
            self.fields["parent"].required = True
        self.apply_styles()

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")
        if self.instance.pk and parent and self.instance.pk in parent.descendant_ids():
            raise forms.ValidationError("不能把机构移动到自己的下级机构中。")
        return parent


class PermissionChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, permission):
        return f"{permission.content_type.model_class()._meta.verbose_name} · {permission.name}"


class RoleForm(StyledFormMixin, forms.ModelForm):
    permissions = PermissionChoiceField(
        label="功能权限",
        queryset=Permission.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "check-grid permission-grid"}),
    )

    class Meta:
        model = Group
        fields = ("name", "permissions")
        labels = {"name": "角色名称"}

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        permissions = Permission.objects.filter(
            content_type__app_label__in=(
                "accounts", "organizations", "assessments", "notices", "system_management", "sessions"
            )
        ).select_related("content_type")
        if request_user and not request_user.is_superuser:
            permissions = permissions.filter(
                pk__in=Permission.objects.filter(
                    group__user=request_user
                ).values_list("pk", flat=True)
            ) | permissions.filter(pk__in=request_user.user_permissions.values_list("pk", flat=True))
        self.fields["permissions"].queryset = permissions.distinct()
        self.apply_styles()


class NoticeManagementForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Notice
        fields = ("title", "notice_type", "content", "is_active")
        widgets = {"content": forms.Textarea(attrs={"rows": 12})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_styles()
