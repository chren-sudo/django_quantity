from django.urls import path

from . import views


app_name = "assessments"

urlpatterns = [
    path("mine/", views.my_application, name="mine"),
    path("class/", views.class_list, name="class_list"),
    path("review/", views.review_list, name="review_list"),
    path("review/batch/", views.batch_review, name="batch_review"),
    path("review/<int:pk>/", views.review_assessment, name="review"),
    path("archive/<int:pk>/", views.archive_assessment, name="archive"),
    path("reports/", views.reports, name="reports"),
    path("material/<int:pk>/", views.download_material, name="material"),
    path("export/", views.export_assessments, name="export"),
]
