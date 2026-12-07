from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from accounts.utils import paginate
from companies.views import get_company
from students.views import get_student

from .eligibility import check_eligibility, open_jobs, visible_jobs
from .forms import JobForm
from .models import Job
from matching.services import compute_match, student_skill_map


# ---------------- Student side ----------------
def _clean(value):
    return " ".join((value or "").split())


def _distinct_ci(values):
    """Unique values, ignoring case and extra spaces, sorted alphabetically."""
    seen = {}
    for value in values:
        value = _clean(value)
        if value and value.lower() not in seen:
            seen[value.lower()] = value
    return sorted(seen.values(), key=str.lower)


@role_required(User.Role.STUDENT)
def search(request):
    student = get_student(request.user)
    q = _clean(request.GET.get("q"))
    location = _clean(request.GET.get("location"))
    job_type = request.GET.get("job_type", "")
    eligible_only = request.GET.get("eligible") == "1"

    # Dropdown options come from the open jobs in the database
    all_jobs = list(open_jobs())
    title_options = _distinct_ci(j.title for j in all_jobs)
    skill_options = _distinct_ci(js.skill.name for j in all_jobs for js in j.job_skills.all())
    location_options = _distinct_ci(j.location for j in all_jobs)

    jobs = all_jobs
    if q:
        needle = q.lower()
        known = {x.lower() for x in title_options + skill_options}
        if needle in known:      # a chosen option: exact match, so "Java" never matches "JavaScript"
            jobs = [j for j in jobs
                    if _clean(j.title).lower() == needle
                    or any(_clean(js.skill.name).lower() == needle for js in j.job_skills.all())]
        else:                    # old links or typed text: keep the earlier "contains" search
            jobs = [j for j in jobs
                    if needle in j.title.lower() or needle in j.description.lower()
                    or needle in (j.company.user.name or "").lower()
                    or any(needle in js.skill.name.lower() for js in j.job_skills.all())]
    if location:
        jobs = [j for j in jobs if _clean(j.location).lower() == location.lower()]
    if job_type in dict(Job.JobType.choices):
        jobs = [j for j in jobs if j.job_type == job_type]

    applied_ids = set(student.applications.values_list("job_id", flat=True))
    results = []
    for job in jobs:
        eligible, reasons = check_eligibility(student, job)     # enforced here, in the backend
        if eligible_only and not eligible:
            continue
        job.eligible, job.reasons, job.applied = eligible, reasons, job.pk in applied_ids
        results.append(job)

    page, querystring = paginate(request, results, per_page=8)
    context = {
        "page": page, "querystring": querystring, "q": q, "location": location,
        "job_type": job_type, "eligible_only": eligible_only, "job_types": Job.JobType.choices,
        "title_options": title_options, "skill_options": skill_options,
        "location_options": location_options,
        "extra_q": q if q and q.lower() not in {x.lower() for x in title_options + skill_options} else "",
        "extra_location": location if location and location.lower() not in {x.lower() for x in location_options} else "",
    }
    return render(request, "jobs/search.html", context)

@role_required(User.Role.STUDENT)
def detail(request, pk):
    student = get_student(request.user)
    job = get_object_or_404(visible_jobs(), pk=pk)
    eligible, reasons = check_eligibility(student, job)
    application = student.applications.filter(job=job).first()
    context = {
        "job": job, "eligible": eligible, "reasons": reasons, "application": application,
        "match": compute_match(student_skill_map(student), job),
    }
    return render(request, "jobs/detail.html", context)

# ---------------- Company side ----------------

@role_required(User.Role.COMPANY)
def manage(request):
    company = get_company(request.user)
    jobs = company.jobs.annotate(applicant_count=Count("applications"))
    return render(request, "jobs/manage.html", {"jobs": jobs})


@role_required(User.Role.COMPANY)
def create(request):
    company = get_company(request.user)
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.company = company
        job.save()
        form.save_skills(job)
        messages.success(request, f"Job '{job.title}' posted successfully.")
        return redirect("jobs:manage")
    return render(request, "jobs/job_form.html", {"form": form, "heading": "Post a New Job", "active": "post"})


@role_required(User.Role.COMPANY)
def edit(request, pk):
    company = get_company(request.user)
    job = get_object_or_404(Job, pk=pk, company=company)  # companies only touch their own jobs
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        form.save()
        form.save_skills(job)
        messages.success(request, "Job updated successfully.")
        return redirect("jobs:manage")
    return render(request, "jobs/job_form.html", {"form": form, "heading": f"Edit: {job.title}", "active": "manage"})


@role_required(User.Role.COMPANY)
@require_POST
def delete(request, pk):
    job = get_object_or_404(Job, pk=pk, company=get_company(request.user))
    title = job.title
    job.delete()
    messages.success(request, f"Job '{title}' deleted.")
    return redirect("jobs:manage")


@role_required(User.Role.COMPANY)
@require_POST
def toggle(request, pk):
    job = get_object_or_404(Job, pk=pk, company=get_company(request.user))
    job.is_active = not job.is_active
    job.save(update_fields=["is_active", "updated_at"])
    messages.success(request, f"Job '{job.title}' is now {'active' if job.is_active else 'closed'}.")
    return redirect("jobs:manage")