from django.urls import path

from . import views

app_name = "resumes"

urlpatterns = [
    path("", views.upload, name="upload"),
    path("analysis/", views.analysis, name="analysis"),
    path("delete/", views.delete, name="delete"),
    path("download/<int:pk>/", views.download, name="download"),
]