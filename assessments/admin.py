from django.contrib import admin

from .models import Assessment, AssessmentRevision, ReviewRecord


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ("user", "total_score", "status", "reviewed_by", "updated_at")
    list_filter = ("status", "user__department")
    search_fields = ("user__username", "user__first_name", "review_comment")
    readonly_fields = ("total_score", "submitted_at", "updated_at")
    autocomplete_fields = ("user", "reviewed_by")


@admin.register(AssessmentRevision)
class AssessmentRevisionAdmin(admin.ModelAdmin):
    list_display = ("assessment", "version", "submitted_by", "created_at")
    list_filter = ("created_at",)
    search_fields = ("assessment__user__username", "assessment__user__first_name")
    readonly_fields = ("assessment", "version", "submitted_by", "snapshot", "created_at")


@admin.register(ReviewRecord)
class ReviewRecordAdmin(admin.ModelAdmin):
    list_display = ("assessment", "status", "reviewer", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("assessment__user__username", "comment")
    readonly_fields = ("assessment", "status", "comment", "reviewer", "created_at")
