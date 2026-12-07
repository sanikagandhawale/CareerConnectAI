from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from adminportal.models import SystemSettings
from companies.models import Company
from notifications.services import notify, notify_many
from students.models import Student

from .forms import CompanyRegistrationForm, LoginForm, StudentRegistrationForm
from .models import User
import hashlib

from django.core.cache import cache
from applications.models import Application
from jobs.eligibility import open_jobs

from .forms import ContactForm

def home(request):
    stats = {
        "students": User.objects.filter(role=User.Role.STUDENT).count(),
        "companies": User.objects.filter(role=User.Role.COMPANY, is_approved=True).count(),
        "jobs": open_jobs().count(),
        "placed": Application.objects.filter(status=Application.Status.SELECTED).values("student").distinct().count(),
    }
    return render(request, "home.html", {"stats": stats})

def about(request):
    return render(request, "about.html")


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        notify_many(User.objects.filter(role=User.Role.ADMIN, is_active=True),
                    "New contact message", f"{form.cleaned_data['name']} sent a message via the contact form.",
                    "", "info", send_email=False)
        messages.success(request, "Thank you! Your message was sent. We will get back to you soon.")
        return redirect("accounts:contact")
    return render(request, "contact.html", {"form": form})

def register_student(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    if not SystemSettings.load().allow_student_registration:
        messages.warning(request, "Student registration is currently closed.")
        return redirect("accounts:home")
    form = StudentRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Student.objects.get_or_create(user=user)
        notify(user, "Welcome to CareerConnect AI",
               "Your student account is ready. Complete your profile and upload your resume to get job recommendations.",
               reverse("students:profile"), "success")
        login(request, user)
        messages.success(request, "Welcome to CareerConnect AI! Your student account is ready.")
        return redirect("accounts:dashboard")
    return render(request, "accounts/register_student.html", {"form": form})


def register_company(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    if not SystemSettings.load().allow_company_registration:
        messages.warning(request, "Company registration is currently closed.")
        return redirect("accounts:home")
    form = CompanyRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Company.objects.get_or_create(user=user)
        notify(user, "Registration received",
               "Your company registration was received and is waiting for admin approval.", "", "info")
        notify_many(User.objects.filter(role=User.Role.ADMIN, is_active=True),
                    "New company registration", f"{user.name} is waiting for approval.",
                    reverse("adminportal:companies") + "?status=pending", "info", send_email=False)
        messages.success(
            request, "Registration submitted! Your company account will be activated after admin approval.")
        return redirect("accounts:login")
    return render(request, "accounts/register_company.html", {"form": form})


MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 600


def _throttle_key(request):
    email = request.POST.get("email", "").lower().strip()
    ip = request.META.get("REMOTE_ADDR", "")
    return "login_fail:" + hashlib.sha256(f"{email}|{ip}".encode()).hexdigest()


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST":
        key = _throttle_key(request)
        if cache.get(key, 0) >= MAX_LOGIN_ATTEMPTS:
            messages.error(request, "Too many failed login attempts. Please try again in 10 minutes.")
            return render(request, "accounts/login.html", {"form": LoginForm()})
        if form.is_valid():
            cache.delete(key)
            login(request, form.user)
            messages.success(request, f"Welcome back, {form.user.name or form.user.username}!")
            return redirect("accounts:dashboard")
        cache.set(key, cache.get(key, 0) + 1, LOCKOUT_SECONDS)
    return render(request, "accounts/login.html", {"form": form})

@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("accounts:home")


def dashboard_redirect(request):
    """Send each logged-in user to the dashboard of their own role."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    return redirect({
        User.Role.STUDENT: "students:dashboard",
        User.Role.COMPANY: "companies:dashboard",
        User.Role.ADMIN: "adminportal:dashboard",
    }[request.user.role])