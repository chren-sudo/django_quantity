from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Max, Min, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from notices.models import Notice
from organizations.models import Department

from system_management.logging import log_operation

from .forms import ArchiveAssessmentForm, AssessmentForm, BatchReviewForm, ReviewForm
from .models import Assessment
from .services import record_review, record_submission, visible_assessments


def _filtered_queryset(request):
    queryset = visible_assessments(request.user)
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    department_id = request.GET.get("department", "").strip()
    if query:
        queryset = queryset.filter(
            Q(user__username__icontains=query) | Q(user__first_name__icontains=query)
        )
    if status in Assessment.Status.values:
        queryset = queryset.filter(status=status)
    if department_id.isdigit():
        queryset = queryset.filter(user__department_id=int(department_id))
    sort_fields = {
        "username": "user__username",
        "name": "user__first_name",
        "department": "user__department__name",
        "moral": "moral_score",
        "culture": "culture_score",
        "health": "health_score",
        "practice": "practice_score",
        "other": "other_score",
        "total": "total_score",
        "status": "status",
        "updated": "updated_at",
    }
    sort = request.GET.get("sort", "updated")
    order = request.GET.get("order", "desc")
    field = sort_fields.get(sort, "updated_at")
    return queryset.order_by(("-" if order != "asc" else "") + field, "user__username")


def _list_context(request):
    query = request.GET.copy()
    query.pop("sort", None)
    query.pop("order", None)
    return {
        "sort_query": query.urlencode(),
        "current_sort": request.GET.get("sort", "updated"),
        "current_order": request.GET.get("order", "desc"),
    }


@login_required
def dashboard(request):
    queryset = (
        visible_assessments(request.user)
        if request.user.has_perm("assessments.view_class_assessments")
        else Assessment.objects.filter(user=request.user)
    )
    own = Assessment.objects.filter(user=request.user).first()
    context = {
        "own_assessment": own,
        "total_count": queryset.count(),
        "pending_count": queryset.filter(status=Assessment.Status.PENDING).count(),
        "approved_count": queryset.filter(status=Assessment.Status.APPROVED).count(),
        "rejected_count": queryset.filter(status=Assessment.Status.REJECTED).count(),
        "recent_assessments": queryset[:5],
        "notices": Notice.objects.filter(is_active=True)[:5],
    }
    return render(request, "assessments/dashboard.html", context)


@login_required
def my_application(request):
    assessment = Assessment.objects.filter(user=request.user).first()
    locked = bool(assessment and assessment.status == Assessment.Status.APPROVED)
    if request.method == "POST":
        if locked:
            raise PermissionDenied("已通过的申请不能继续修改。")
        form = AssessmentForm(request.POST, request.FILES, instance=assessment)
        if form.is_valid():
            with transaction.atomic():
                saved = form.save(commit=False)
                saved.user = request.user
                saved.status = Assessment.Status.PENDING
                saved.review_comment = ""
                saved.reviewed_by = None
                saved.reviewed_at = None
                saved.is_archived = False
                saved.archived_by = None
                saved.archived_at = None
                saved.archive_reason = ""
                saved.save()
                record_submission(saved, request.user)
                log_operation(request, "提交量化申请", saved.user.username, f"总分 {saved.total_score}")
            messages.success(request, "量化申请已提交，当前状态为待审核。")
            return redirect("assessments:mine")
    else:
        form = AssessmentForm(instance=assessment, locked=locked)
    return render(
        request,
        "assessments/application_form.html",
        {
            "form": form,
            "assessment": assessment,
            "locked": locked,
            "revisions": assessment.revisions.select_related("submitted_by") if assessment else (),
            "review_records": assessment.review_records.select_related("reviewer") if assessment else (),
        },
    )


@login_required
@permission_required("assessments.view_class_assessments", raise_exception=True)
def class_list(request):
    queryset = _filtered_queryset(request)
    page = Paginator(queryset, 12).get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "status_choices": Assessment.Status.choices,
        **_list_context(request),
    }
    return render(
        request,
        "assessments/class_list.html",
        context,
    )


@login_required
@permission_required("assessments.review_assessment", raise_exception=True)
def review_list(request):
    queryset = _filtered_queryset(request)
    page = Paginator(queryset, 12).get_page(request.GET.get("page"))
    visible_department_ids = queryset.values_list("user__department_id", flat=True).distinct()
    departments = Department.objects.filter(id__in=visible_department_ids)
    context = {
        "page_obj": page,
        "departments": departments,
        "status_choices": Assessment.Status.choices,
        **_list_context(request),
    }
    return render(
        request,
        "assessments/review_list.html",
        context,
    )


@login_required
@permission_required("assessments.review_assessment", raise_exception=True)
def review_assessment(request, pk):
    assessment = get_object_or_404(visible_assessments(request.user), pk=pk)
    if request.method == "POST":
        form = ReviewForm(request.POST, instance=assessment)
        if form.is_valid():
            with transaction.atomic():
                reviewed = form.save(commit=False)
                reviewed.reviewed_by = request.user
                reviewed.reviewed_at = timezone.now()
                reviewed.save()
                record_review(reviewed, request.user)
                log_operation(
                    request,
                    "审核量化申请",
                    reviewed.user.username,
                    f"{reviewed.get_status_display()}：{reviewed.review_comment}",
                )
            messages.success(request, f"{assessment.user.display_name} 的申请已审核。")
            return redirect("assessments:review_list")
    else:
        form = ReviewForm(instance=assessment)
    return render(
        request,
        "assessments/review_form.html",
        {
            "assessment": assessment,
            "form": form,
            "revisions": assessment.revisions.select_related("submitted_by"),
            "review_records": assessment.review_records.select_related("reviewer"),
        },
    )


@login_required
@permission_required("assessments.review_assessment", raise_exception=True)
def batch_review(request):
    if request.method != "POST":
        return redirect("assessments:review_list")
    queryset = visible_assessments(request.user)
    form = BatchReviewForm(request.POST, queryset=queryset)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect("assessments:review_list")
    selected = form.cleaned_data["selected"]
    status = form.cleaned_data["status"]
    comment = form.cleaned_data["review_comment"].strip()
    with transaction.atomic():
        for assessment in selected:
            assessment.status = status
            assessment.review_comment = comment
            assessment.reviewed_by = request.user
            assessment.reviewed_at = timezone.now()
            assessment.save()
            record_review(assessment, request.user)
        log_operation(
            request,
            "批量审核量化申请",
            f"{selected.count()} 条",
            f"{dict(Assessment.Status.choices)[status]}：{comment}",
        )
    messages.success(request, f"已完成 {selected.count()} 条申请的批量审核。")
    return redirect("assessments:review_list")


@login_required
@permission_required("assessments.archive_assessment", raise_exception=True)
def archive_assessment(request, pk):
    assessment = get_object_or_404(visible_assessments(request.user), pk=pk)
    if request.method == "POST":
        form = ArchiveAssessmentForm(request.POST)
        if form.is_valid():
            assessment.is_archived = True
            assessment.archived_by = request.user
            assessment.archived_at = timezone.now()
            assessment.archive_reason = form.cleaned_data["archive_reason"]
            assessment.save()
            log_operation(
                request,
                "作废量化申请",
                assessment.user.username,
                assessment.archive_reason,
            )
            messages.success(request, f"{assessment.user.display_name} 的申请已作废，历史记录仍完整保留。")
            return redirect("assessments:review_list")
    else:
        form = ArchiveAssessmentForm()
    return render(
        request,
        "management/form.html",
        {
            "form": form,
            "title": f"作废申请 · {assessment.user.display_name}",
            "eyebrow": "ARCHIVE ASSESSMENT",
            "submit_label": "确认作废",
        },
    )


@login_required
@permission_required("assessments.view_class_assessments", raise_exception=True)
def reports(request):
    queryset = _filtered_queryset(request)
    summary = queryset.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status=Assessment.Status.PENDING)),
        approved=Count("id", filter=Q(status=Assessment.Status.APPROVED)),
        rejected=Count("id", filter=Q(status=Assessment.Status.REJECTED)),
        average=Avg("total_score"),
        highest=Max("total_score"),
        lowest=Min("total_score"),
    )
    department_rows = queryset.values("user__department__name").annotate(
        total=Count("id"),
        pending=Count("id", filter=Q(status=Assessment.Status.PENDING)),
        approved=Count("id", filter=Q(status=Assessment.Status.APPROVED)),
        rejected=Count("id", filter=Q(status=Assessment.Status.REJECTED)),
        average=Avg("total_score"),
    ).order_by("user__department__name")
    return render(
        request,
        "assessments/reports.html",
        {"summary": summary, "department_rows": department_rows},
    )


@login_required
def download_material(request, pk):
    if request.user.has_perm("assessments.view_class_assessments"):
        queryset = visible_assessments(request.user)
    else:
        queryset = Assessment.objects.filter(user=request.user)
    assessment = get_object_or_404(queryset, pk=pk)
    if not assessment.material:
        raise Http404("该申请没有已迁移的支撑材料。")
    return FileResponse(
        assessment.material.open("rb"),
        as_attachment=True,
        filename=assessment.material.name.rsplit("/", 1)[-1],
    )


@login_required
@permission_required("assessments.export_assessments", raise_exception=True)
def export_assessments(request):
    queryset = _filtered_queryset(request)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "综合素质测评"
    headers = [
        "学号/工号",
        "姓名",
        "所属机构",
        "思想道德",
        "科学文化",
        "身心健康",
        "实践创新",
        "其他",
        "总分",
        "审核状态",
        "审核意见",
    ]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2457C5")
        cell.alignment = Alignment(horizontal="center")
    for item in queryset:
        sheet.append(
            [
                item.user.username,
                item.user.display_name,
                item.user.department.full_name if item.user.department else "未分配",
                float(item.moral_score),
                float(item.culture_score),
                float(item.health_score),
                float(item.practice_score),
                float(item.other_score),
                float(item.total_score),
                item.get_status_display(),
                item.review_comment,
            ]
        )
    widths = (16, 14, 38, 12, 12, 12, 12, 10, 10, 12, 30)
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[chr(64 + index)].width = width
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = "综合素质测评数据.xlsx"
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(filename)}"
    workbook.save(response)
    log_operation(request, "导出量化数据", detail=f"导出 {queryset.count()} 条申请")
    return response
