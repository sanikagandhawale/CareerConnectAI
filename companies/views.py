from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from accounts.models import User

from .forms import CompanyProfileForm
from .models import Company
from applications.models import Application
from django.utils import timezone

from interviews.models import Interview


def get_company(user):
    return Company.objects.get_or_create(user=user)[0]


@role_required(User.Role.COMPANY)
def dashboard(request):
    company = get_company(request.user)
    applications = Application.objects.filter(job__company=company)
    context = {
        "company": company,
        "completion": company.completion_percent,
        "missing": company.missing_items,
        "total_jobs": company.jobs.count(),
        "active_jobs": company.jobs.filter(is_active=True).count(),
        "total_applicants": applications.count(),
        "shortlisted": applications.filter(status=Application.Status.SHORTLISTED).count(),
        "pending": applications.filter(
            status__in=[Application.Status.APPLIED, Application.Status.UNDER_REVIEW]).count(),
        "upcoming_interviews": Interview.objects.filter(
            application__job__company=company, status=Interview.Status.SCHEDULED,
            date__gte=timezone.localdate()).count(),
    }
    return render(request, "companies/dashboard.html", context)

@role_required(User.Role.COMPANY)
def profile(request):
    company = get_company(request.user)
    form = CompanyProfileForm(request.POST or None, instance=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Company profile updated successfully.")
        return redirect("companies:profile")
    return render(request, "companies/profile.html", {"form": form, "company": company})