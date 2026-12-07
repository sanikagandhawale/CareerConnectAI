import csv

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from applications.models import Application
from interviews.models import Interview
from jobs.models import Job
from matching.services import rank_applicants
from notifications.models import Notification
from notifications.services import notify, notify_many

from .forms import BroadcastForm, SystemSettingsForm
from .models import AdminProfile, SystemSettings

ADMIN = User.Role.ADMIN


def paginate(request, queryset, per_page=10):
    page = Paginator(queryset, per_page).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return page, params.urlencode()


@role_required(ADMIN)
def dashboard(request):
    AdminProfile.objects.get_or_create(user=request.user)
    companies = User.objects.filter(role=User.Role.COMPANY)
    context = {
        "total_students": User.objects.filter(role=User.Role.STUDENT).count(),
        "approved_companies": companies.filter(is_approved=True).count(),
        "pending_companies": companies.filter(is_approved=False, is_active=True).count(),
        "recent_pending": companies.filter(is_approved=False, is_active=True).order_by("-created_at")[:5],
        "total_jobs": Job.objects.count(),
        "total_applications": Application.objects.count(),
        "shortlisted": Application.objects.filter(status=Application.Status.SHORTLISTED).count(),
        "selected": Application.objects.filter(status=Application.Status.SELECTED).count(),
    }
    return render(request, "adminportal/dashboard.html", context)

@role_required(ADMIN)
def manage_students(request):
    students = User.objects.filter(role=User.Role.STUDENT).select_related("student_profile")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        students = students.filter(
            Q(name__icontains=q) | Q(email__icontains=q) | Q(student_profile__department__icontains=q)
        )
    if status == "active":
        students = students.filter(is_active=True)
    elif status == "inactive":
        students = students.filter(is_active=False)
    page, querystring = paginate(request, students)
    return render(request, "adminportal/students.html",
                  {"page": page, "q": q, "status": status, "querystring": querystring})


@role_required(ADMIN)
@require_POST
def toggle_student(request, pk):
    student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
    student.is_active = not student.is_active
    student.save(update_fields=["is_active", "updated_at"])
    state = "activated" if student.is_active else "deactivated"
    messages.success(request, f"{student.name or student.email} has been {state}.")
    return redirect(request.POST.get("next") or "adminportal:students")


@role_required(ADMIN)
def manage_companies(request):
    companies = User.objects.filter(role=User.Role.COMPANY).select_related("company_profile")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        companies = companies.filter(Q(name__icontains=q) | Q(email__icontains=q))
    if status == "pending":
        companies = companies.filter(is_approved=False, is_active=True)
    elif status == "approved":
        companies = companies.filter(is_approved=True)
    elif status == "rejected":
        companies = companies.filter(is_approved=False, is_active=False)
    page, querystring = paginate(request, companies)
    return render(request, "adminportal/companies.html",
                  {"page": page, "q": q, "status": status, "querystring": querystring})


@role_required(ADMIN)
@require_POST
def approve_company(request, pk):
    company = get_object_or_404(User, pk=pk, role=User.Role.COMPANY)
    company.is_approved = True
    company.is_active = True
    company.save(update_fields=["is_approved", "is_active", "updated_at"])
    notify(company, "Your company account is approved",
           "Your company registration has been approved. You can now log in and start posting jobs.",
           reverse("companies:dashboard"), "success")
    messages.success(request, f"{company.name} approved. A notification email was sent.")
    return redirect(request.POST.get("next") or "adminportal:companies")

@role_required(ADMIN)
@require_POST
def reject_company(request, pk):
    company = get_object_or_404(User, pk=pk, role=User.Role.COMPANY)
    company.is_approved = False
    company.is_active = False
    company.save(update_fields=["is_approved", "is_active", "updated_at"])
    messages.warning(request, f"{company.name} has been rejected.")
    return redirect(request.POST.get("next") or "adminportal:companies")

@role_required(ADMIN)
def manage_jobs(request):
    jobs = Job.objects.select_related("company__user")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        jobs = jobs.filter(Q(title__icontains=q) | Q(company__user__name__icontains=q) | Q(location__icontains=q))
    if status == "active":
        jobs = jobs.filter(is_active=True)
    elif status == "closed":
        jobs = jobs.filter(is_active=False)
    page, querystring = paginate(request, jobs)
    return render(request, "adminportal/jobs.html",
                  {"page": page, "q": q, "status": status, "querystring": querystring})


@role_required(ADMIN)
@require_POST
def toggle_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    job.is_active = not job.is_active
    job.save(update_fields=["is_active", "updated_at"])
    messages.success(request, f"'{job.title}' is now {'active' if job.is_active else 'closed'}.")
    return redirect(request.POST.get("next") or "adminportal:jobs")


@role_required(ADMIN)
@require_POST
def delete_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    title = job.title
    job.delete()
    messages.success(request, f"Job '{title}' deleted.")
    return redirect("adminportal:jobs")


@role_required(ADMIN)
def manage_applications(request):
    applications = Application.objects.select_related("student__user", "job__company__user")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        applications = applications.filter(
            Q(student__user__name__icontains=q) | Q(job__title__icontains=q)
            | Q(job__company__user__name__icontains=q)
        )
    if status in dict(Application.Status.choices):
        applications = applications.filter(status=status)
    page, querystring = paginate(request, applications)
    context = {"page": page, "q": q, "status": status, "querystring": querystring,
               "statuses": Application.Status.choices}
    return render(request, "adminportal/applications.html", context)

@role_required(ADMIN)
def job_ranking(request, pk):
    job = get_object_or_404(
        Job.objects.select_related("company__user").prefetch_related("job_skills__skill"), pk=pk)
    sort = request.GET.get("sort", "match")
    if sort not in ("match", "cgpa", "date"):
        sort = "match"
    return render(request, "adminportal/job_ranking.html",
                  {"job": job, "rows": rank_applicants(job, sort), "sort": sort})


@role_required(ADMIN)
def manage_interviews(request):
    interviews = Interview.objects.select_related(
        "application__student__user", "application__job__company__user")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        interviews = interviews.filter(
            Q(application__student__user__name__icontains=q) | Q(application__job__title__icontains=q)
            | Q(application__job__company__user__name__icontains=q))
    if status in dict(Interview.Status.choices):
        interviews = interviews.filter(status=status)
    page, querystring = paginate(request, interviews)
    return render(request, "adminportal/interviews.html", {
        "page": page, "q": q, "status": status, "querystring": querystring,
        "statuses": Interview.Status.choices})


@role_required(ADMIN)
@require_POST
def cancel_interview(request, pk):
    interview = get_object_or_404(
        Interview.objects.select_related("application__student__user", "application__job__company"), pk=pk)
    interview.status = Interview.Status.CANCELLED
    interview.save(update_fields=["status", "updated_at"])
    application = interview.application
    notify(application.student.user, f"Interview cancelled: {application.job.title}",
           f"The placement office cancelled the {interview.round_name} on {interview.date:%d %b %Y}.",
           reverse("interviews:my_schedule"), "warning")
    messages.success(request, "Interview cancelled and the student was notified.")
    return redirect("adminportal:interviews")


@role_required(ADMIN)
def reports(request):
    total_students = User.objects.filter(role=User.Role.STUDENT).count()
    placed = Application.objects.filter(status=Application.Status.SELECTED).values("student").distinct().count()
    context = {
        "total_students": total_students,
        "placed_students": placed,
        "placement_percent": round(placed / total_students * 100, 1) if total_students else 0,
        "by_status": [(label, Application.objects.filter(status=value).count())
                      for value, label in Application.Status.choices],
        "by_company": Application.objects.values("job__company__user__name").annotate(
            total=Count("id"), selected=Count("id", filter=Q(status=Application.Status.SELECTED))
        ).order_by("-total")[:10],
        "by_department": Application.objects.filter(status=Application.Status.SELECTED).values(
            "student__department").annotate(total=Count("student", distinct=True)).order_by("-total"),
    }
    return render(request, "adminportal/reports.html", context)


@role_required(ADMIN)
def export_applications(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="applications_report.csv"'
    writer = csv.writer(response)
    writer.writerow(["Student", "Email", "Department", "CGPA", "Company", "Job", "Status", "Applied on"])
    rows = Application.objects.select_related("student__user", "job__company__user")
    for a in rows:
        writer.writerow([
            a.student.user.name, a.student.user.email, a.student.department, a.student.cgpa,
            a.job.company.user.name, a.job.title, a.get_status_display(), a.applied_at.strftime("%Y-%m-%d"),
        ])
    return response


@role_required(ADMIN)
def send_announcement(request):
    form = BroadcastForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        users = User.objects.filter(is_active=True).filter(
            Q(role=User.Role.STUDENT) | Q(role=User.Role.COMPANY, is_approved=True))
        if data["audience"] != "all":
            users = users.filter(role=data["audience"])
        count = notify_many(users, data["title"], data["message"], send_email=data["send_email"])
        messages.success(request, f"Announcement sent to {count} user(s).")
        return redirect("adminportal:announcements")
    recent = Notification.objects.select_related("user")[:20]
    return render(request, "adminportal/announcements.html", {"form": form, "recent": recent})


@role_required(ADMIN)
def system_settings(request):
    form = SystemSettingsForm(request.POST or None, instance=SystemSettings.load())
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "System settings saved.")
        return redirect("adminportal:settings")
    return render(request, "adminportal/settings.html", {"form": form})