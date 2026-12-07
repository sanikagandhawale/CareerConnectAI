from django.urls import path
from . import views, views_education, views_picture
from . import views
from . import views, views_education, views_picture, views_settings

app_name = "students"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("skills/", views.skills, name="skills"),
    path("skills/<int:pk>/remove/", views.skill_remove, name="skill_remove"),
    path("education/", views_education.education_list, name="education"),
    path("education/add/", views_education.education_add, name="education_add"),
    path("education/<int:pk>/edit/", views_education.education_edit, name="education_edit"),
    path("education/<int:pk>/delete/", views_education.education_delete, name="education_delete"),
    path("profile/picture/", views_picture.picture_upload, name="picture_upload"),
    path("profile/picture/remove/", views_picture.picture_remove, name="picture_remove"),
    path("profile-picture/<int:pk>/", views_picture.picture_serve, name="profile_picture"),
    path("settings/", views_settings.settings_view, name="settings"),
]