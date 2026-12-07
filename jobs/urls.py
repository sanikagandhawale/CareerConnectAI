from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.search, name="search"),
    path("<int:pk>/", views.detail, name="detail"),
    path("company/", views.manage, name="manage"),
    path("company/new/", views.create, name="create"),
    path("company/<int:pk>/edit/", views.edit, name="edit"),
    path("company/<int:pk>/delete/", views.delete, name="delete"),
    path("company/<int:pk>/toggle/", views.toggle, name="toggle"),
]