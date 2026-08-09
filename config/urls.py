from django.contrib import admin
from django.urls import include, path

from assessments.views import dashboard


admin.site.site_header = "综合素质测评系统管理"
admin.site.site_title = "综合测评管理"
admin.site.index_title = "系统数据管理"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("assessments/", include("assessments.urls")),
    path("notices/", include("notices.urls")),
    path("management/", include("system_management.urls")),
    path("", dashboard, name="dashboard"),
]
