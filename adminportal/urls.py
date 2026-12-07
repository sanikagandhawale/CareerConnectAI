from django.urls import path

from . import views

app_name = "adminportal"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("students/", views.manage_students, name="students"),
    path("students/<int:pk>/toggle/", views.toggle_student, name="toggle_student"),
    path("companies/", views.manage_companies, name="companies"),
    path("companies/<int:pk>/approve/", views.approve_company, name="approve_company"),
    path("companies/<int:pk>/reject/", views.reject_company, name="reject_company"),
    path("jobs/", views.manage_jobs, name="jobs"),
    path("jobs/<int:pk>/toggle/", views.toggle_job, name="toggle_job"),
    path("jobs/<int:pk>/delete/", views.delete_job, name="delete_job"),
    path("jobs/<int:pk>/ranking/", views.job_ranking, name="job_ranking"),
    path("applications/", views.manage_applications, name="applications"),
    path("interviews/", views.manage_interviews, name="interviews"),
    path("interviews/<int:pk>/cancel/", views.cancel_interview, name="cancel_interview"),
    path("reports/", views.reports, name="reports"),
    path("reports/export/", views.export_applications, name="export_applications"),
    path("announcements/", views.send_announcement, name="announcements"),
    path("settings/", views.system_settings, name="settings"),
]