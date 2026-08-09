from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

from django import forms
from django.conf import settings

from .models import Assessment


SCORE_FIELDS = (
    "moral_score",
    "culture_score",
    "health_score",
    "practice_score",
    "other_score",
)


class AssessmentForm(forms.ModelForm):
    clear_material = forms.BooleanField(required=False, label="移除当前材料")

    class Meta:
        model = Assessment
        fields = (
            "moral_score",
            "moral_reason",
            "culture_score",
            "culture_reason",
            "health_score",
            "health_reason",
            "practice_score",
            "practice_reason",
            "other_score",
            "other_reason",
            "material",
        )
        widgets = {
            "moral_reason": forms.Textarea(attrs={"rows": 3}),
            "culture_reason": forms.Textarea(attrs={"rows": 3}),
            "health_reason": forms.Textarea(attrs={"rows": 3}),
            "practice_reason": forms.Textarea(attrs={"rows": 3}),
            "other_reason": forms.Textarea(attrs={"rows": 3}),
            "material": forms.FileInput(
                attrs={"accept": ".zip,.pdf,.doc,.docx,.jpg,.jpeg,.png"}
            ),
        }

    def __init__(self, *args, **kwargs):
        locked = kwargs.pop("locked", False)
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "material":
                css_class = "material-file-input"
            elif name == "clear_material":
                css_class = "material-clear-input"
            else:
                css_class = "form-control"
            field.widget.attrs.setdefault("class", css_class)
        for name in SCORE_FIELDS:
            self.fields[name].widget.attrs.update(
                {"step": "1", "min": "0", "inputmode": "numeric"}
            )
            if not self.is_bound and self.instance.pk and not locked:
                value = getattr(self.instance, name, 0)
                self.initial[name] = int(Decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if locked:
            for field in self.fields.values():
                field.disabled = True

    def clean_material(self):
        material = self.cleaned_data.get("material")
        if not material:
            return material
        if material.size > settings.MAX_UPLOAD_SIZE:
            raise forms.ValidationError("文件不能超过 50MB。")
        allowed = {".zip", ".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png"}
        if Path(material.name).suffix.lower() not in allowed:
            raise forms.ValidationError("仅支持 ZIP、PDF、Word 或常见图片文件。")
        return material

    def clean(self):
        cleaned = super().clean()
        for field_name in SCORE_FIELDS:
            value = cleaned.get(field_name)
            if value is not None and value != value.to_integral_value():
                self.add_error(field_name, "分数必须按整数填写，不能输入小数。")
        if cleaned.get("clear_material"):
            if self.files.get("material"):
                self.add_error("material", "替换材料和移除材料不能同时选择。")
            else:
                cleaned["material"] = False
        return cleaned


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Assessment
        fields = ("status", "review_comment")
        widgets = {
            "status": forms.Select(attrs={"class": "form-select"}),
            "review_comment": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = (
            (Assessment.Status.APPROVED, "通过"),
            (Assessment.Status.REJECTED, "驳回"),
        )

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("review_comment", "").strip():
            self.add_error("review_comment", "审核通过或驳回都必须填写审核意见。")
        return cleaned


class BatchReviewForm(forms.Form):
    selected = forms.ModelMultipleChoiceField(
        label="选择申请",
        queryset=Assessment.objects.none(),
        widget=forms.CheckboxSelectMultiple,
    )
    status = forms.ChoiceField(
        label="审核结果",
        choices=((Assessment.Status.APPROVED, "通过"), (Assessment.Status.REJECTED, "驳回")),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    review_comment = forms.CharField(
        label="统一审核意见",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "填写本次批量审核意见"}),
    )

    def __init__(self, *args, queryset=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["selected"].queryset = queryset if queryset is not None else Assessment.objects.none()


class ArchiveAssessmentForm(forms.Form):
    archive_reason = forms.CharField(
        label="作废原因",
        max_length=255,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        help_text="作废后记录仍保留在数据库和历史日志中，不会物理删除。",
    )
