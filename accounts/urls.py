from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/student/", views.register_student, name="register_student"),
    path("register/company/", views.register_company, name="register_company"),
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
]