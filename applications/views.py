from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from accounts.utils import paginate
from companies.views import get_company
from jobs.eligibility import check_eligibility, visible_jobs
from jobs.models import Job
from students.views import get_student

from .emails import notify_applied, notify_status_change
from .models import Application, ApplicationHistory
from matching.services import compute_match, rank_applicants, student_skill_map
from adminportal.models import SystemSettings

# ---------------- Student side ----------------

@role_required(User.Role.STUDENT)
@require_POST
def apply(request, job_pk):
    student = get_student(request.user)
    job = get_object_or_404(visible_jobs(), pk=job_pk)

    eligible, reasons = check_eligibility(student, job)
    if not eligible:
        messages.error(request, "You are not eligible for this job. " + " ".join(reasons))
        return redirect("jobs:detail", pk=job.pk)
    limit = SystemSettings.load().max_applications_per_student
    if limit and student.applications.count() >= limit and not student.applications.filter(job=job).exists():
        messages.error(request, f"You can apply to at most {limit} job(s).")
        return redirect("jobs:detail", pk=job.pk)
    application, created = Application.objects.get_or_create(
        student=student, job=job,
        defaults={"cover_note": request.POST.get("cover_note", "").strip()[:1000]},
    )
    if created:
        ApplicationHistory.objects.create(
            application=application, status=Application.Status.APPLIED,
            note="Application submitted.", changed_by=request.user,
        )
        notify_applied(application)
        messages.success(request, f"Applied for {job.title} successfully.")
    else:
        messages.info(request, "You have already applied for this job.")
    return redirect("applications:detail", pk=application.pk)


@role_required(User.Role.STUDENT)
def my_list(request):
    student = get_student(request.user)
    status = request.GET.get("status", "")
    applications = student.applications.select_related("job__company__user")
    if status in dict(Application.Status.choices):
        applications = applications.filter(status=status)
    page, querystring = paginate(request, applications)
    context = {"page": page, "querystring": querystring, "status": status,
               "statuses": Application.Status.choices}
    return render(request, "applications/my_list.html", context)


@role_required(User.Role.STUDENT)
def detail(request, pk):
    student = get_student(request.user)
    application = get_object_or_404(
        Application.objects.select_related("job__company__user"), pk=pk, student=student)
    return render(request, "applications/detail.html", {"application": application})


# ---------------- Company side ----------------

@role_required(User.Role.COMPANY)
def applicants(request, job_pk):
    job = get_object_or_404(Job, pk=job_pk, company=get_company(request.user))
    status = request.GET.get("status", "")
    sort = request.GET.get("sort", "date")

    items = job.applications.select_related("student__user")
    if status in dict(Application.Status.choices):
        items = items.filter(status=status)
    items = items.order_by("-student__cgpa", "-applied_at") if sort == "cgpa" else items.order_by("-applied_at")

    page, querystring = paginate(request, items)
    context = {"job": job, "page": page, "querystring": querystring, "status": status,
               "sort": sort, "statuses": Application.Status.choices}
    return render(request, "applications/applicants.html", context)


@role_required(User.Role.COMPANY)
def candidate(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("student__user", "job"),
        pk=pk, job__company=get_company(request.user),
    )
    student = application.student
    eligible, reasons = check_eligibility(student, application.job, check_open=False)
    context = {
        "application": application,
        "student": student,
        "skills": student.student_skills.select_related("skill"),
        "match": compute_match(student_skill_map(student), application.job),
        "eligible": eligible,
        "reasons": reasons,
        "allowed_statuses": [(s.value, s.label) for s in Application.COMPANY_STATUSES],
    }
    return render(request, "applications/candidate.html", context)


@role_required(User.Role.COMPANY)
def ranking(request, job_pk):
    job = get_object_or_404(
        Job.objects.prefetch_related("job_skills__skill"), pk=job_pk, company=get_company(request.user))
    sort = request.GET.get("sort", "match")
    if sort not in ("match", "cgpa", "date"):
        sort = "match"
    return render(request, "applications/ranking.html",
                  {"job": job, "rows": rank_applicants(job, sort), "sort": sort})

@role_required(User.Role.COMPANY)
@require_POST
def update_status(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("student__user", "job__company__user"),
        pk=pk, job__company=get_company(request.user),
    )
    new_status = request.POST.get("status", "")
    allowed = {s.value for s in Application.COMPANY_STATUSES}
    if new_status not in allowed:
        messages.error(request, "Invalid status selected.")
    elif new_status == application.status:
        messages.info(request, "The application already has that status.")
    else:
        application.status = new_status
        application.save(update_fields=["status", "updated_at"])
        ApplicationHistory.objects.create(
            application=application, status=new_status,
            note=request.POST.get("note", "").strip()[:255], changed_by=request.user,
        )
        notify_status_change(application)
        messages.success(request, f"Status updated to {application.get_status_display()}. The student was notified.")
    return redirect("applications:candidate", pk=application.pk)
