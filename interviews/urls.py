from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.my_schedule, name="my_schedule"),
    path("company/", views.manage, name="manage"),
    path("company/schedule/<int:application_pk>/", views.schedule, name="schedule"),
    path("company/<int:pk>/edit/", views.edit, name="edit"),
    path("company/<int:pk>/cancel/", views.cancel, name="cancel"),
    path("company/<int:pk>/complete/", views.complete, name="complete"),
]