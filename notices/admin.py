from django.contrib import admin

from .models import Notice


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ("title", "notice_type", "author", "is_active", "published_at")
    list_filter = ("notice_type", "is_active")
    search_fields = ("title", "content")

