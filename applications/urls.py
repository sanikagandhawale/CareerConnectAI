from django.urls import path

from . import views

app_name = "applications"

urlpatterns = [
    path("apply/<int:job_pk>/", views.apply, name="apply"),
    path("my/", views.my_list, name="my_list"),
    path("my/<int:pk>/", views.detail, name="detail"),
    path("company/job/<int:job_pk>/", views.applicants, name="applicants"),
    path("company/<int:pk>/", views.candidate, name="candidate"),
    path("company/<int:pk>/status/", views.update_status, name="update_status"),
        path("company/job/<int:job_pk>/ranking/", views.ranking, name="ranking"),
]