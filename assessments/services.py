from django.db.models import Max, QuerySet

from .models import Assessment, AssessmentRevision, ReviewRecord


def visible_assessments(user) -> QuerySet:
    queryset = Assessment.objects.filter(is_archived=False).select_related(
        "user", "user__department", "reviewed_by"
    )
    if user.is_superuser or user.data_scope == user.Scope.ALL:
        return queryset
    if not user.department_id:
        return queryset.filter(user=user)
    if user.data_scope == user.Scope.DEPARTMENT:
        return queryset.filter(user__department_id__in=user.department.descendant_ids())
    return queryset.filter(user__department_id=user.department_id)


def record_submission(assessment, submitted_by):
    latest = assessment.revisions.aggregate(latest=Max("version"))["latest"] or 0
    return AssessmentRevision.objects.create(
        assessment=assessment,
        version=latest + 1,
        submitted_by=submitted_by,
        snapshot=assessment.snapshot(),
    )


def record_review(assessment, reviewer):
    return ReviewRecord.objects.create(
        assessment=assessment,
        status=assessment.status,
        comment=assessment.review_comment,
        reviewer=reviewer,
    )
