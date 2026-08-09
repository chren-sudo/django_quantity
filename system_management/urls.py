from django.urls import path

from . import views


app_name = "management"

urlpatterns = [
    path("", views.management_home, name="home"),
    path("users/", views.user_list, name="user_list"),
    path("users/new/", views.user_create, name="user_create"),
    path("users/import/", views.user_import, name="user_import"),
    path("users/import/template/", views.user_import_template, name="user_import_template"),
    path("users/export/", views.user_export, name="user_export"),
    path("users/<int:pk>/edit/", views.user_edit, name="user_edit"),
    path("users/<int:pk>/password/", views.user_password, name="user_password"),
    path("users/<int:pk>/toggle/", views.user_toggle, name="user_toggle"),
    path("departments/", views.department_list, name="department_list"),
    path("departments/new/", views.department_form, name="department_create"),
    path("departments/<int:pk>/edit/", views.department_form, name="department_edit"),
    path("departments/<int:pk>/delete/", views.department_delete, name="department_delete"),
    path("roles/", views.role_list, name="role_list"),
    path("roles/new/", views.role_form, name="role_create"),
    path("roles/<int:pk>/edit/", views.role_form, name="role_edit"),
    path("roles/<int:pk>/delete/", views.role_delete, name="role_delete"),
    path("notices/", views.notice_list, name="notice_list"),
    path("notices/new/", views.notice_form, name="notice_create"),
    path("notices/<int:pk>/edit/", views.notice_form, name="notice_edit"),
    path("notices/<int:pk>/delete/", views.notice_delete, name="notice_delete"),
    path("logs/operations/", views.operation_log_list, name="operation_logs"),
    path("logs/logins/", views.login_log_list, name="login_logs"),
    path("online/", views.online_users, name="online_users"),
    path("online/<str:session_key>/terminate/", views.terminate_session, name="terminate_session"),
]
