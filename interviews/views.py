from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from accounts.utils import paginate
from applications.models import Application, ApplicationHistory
from companies.views import get_company
from notifications.services import notify
from students.views import get_student

from .forms import InterviewForm
from .models import Interview


def _describe(interview):
    return (f"{interview.round_name} on {interview.date:%d %b %Y} at {interview.time:%H:%M} "
            f"({interview.get_mode_display()}). {interview.location_text}")


def _own_interview(request, pk):
    return get_object_or_404(
        Interview.objects.select_related("application__student__user", "application__job__company"),
        pk=pk, application__job__company=get_company(request.user),
    )


# ---------------- Company ----------------

@role_required(User.Role.COMPANY)
def manage(request):
    company = get_company(request.user)
    status = request.GET.get("status", "")
    interviews = Interview.objects.filter(application__job__company=company).select_related(
        "application__student__user", "application__job")
    if status in dict(Interview.Status.choices):
        interviews = interviews.filter(status=status)
    page, querystring = paginate(request, interviews)
    return render(request, "interviews/manage.html", {
        "page": page, "querystring": querystring, "status": status, "statuses": Interview.Status.choices})


@role_required(User.Role.COMPANY)
def schedule(request, application_pk):
    application = get_object_or_404(
        Application.objects.select_related("student__user", "job"),
        pk=application_pk, job__company=get_company(request.user),
    )
    if application.status == Application.Status.REJECTED:
        messages.error(request, "You cannot schedule an interview for a rejected candidate.")
        return redirect("applications:candidate", pk=application.pk)

    form = InterviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        interview = form.save(commit=False)
        interview.application = application
        interview.save()
        if application.status != Application.Status.INTERVIEW:
            application.status = Application.Status.INTERVIEW
            application.save(update_fields=["status", "updated_at"])
            ApplicationHistory.objects.create(
                application=application, status=Application.Status.INTERVIEW,
                note=f"{interview.round_name} scheduled for {interview.date:%d %b %Y}.", changed_by=request.user)
        notify(application.student.user, f"Interview scheduled: {application.job.title}",
               f"{application.job.company} scheduled an interview. {_describe(interview)}"
               + (f" Instructions: {interview.instructions}" if interview.instructions else ""),
               reverse("interviews:my_schedule"), "success")
        messages.success(request, "Interview scheduled. The student was notified.")
        return redirect("interviews:manage")
    return render(request, "interviews/form.html",
                  {"form": form, "application": application, "heading": "Schedule Interview"})


@role_required(User.Role.COMPANY)
def edit(request, pk):
    interview = _own_interview(request, pk)
    if interview.status != Interview.Status.SCHEDULED:
        messages.error(request, "Only scheduled interviews can be edited.")
        return redirect("interviews:manage")
    form = InterviewForm(request.POST or None, instance=interview)
    if request.method == "POST" and form.is_valid():
        form.save()
        application = interview.application
        notify(application.student.user, f"Interview updated: {application.job.title}",
               f"Your interview details changed. {_describe(interview)}",
               reverse("interviews:my_schedule"), "info")
        messages.success(request, "Interview updated. The student was notified.")
        return redirect("interviews:manage")
    return render(request, "interviews/form.html",
                  {"form": form, "application": interview.application, "heading": "Edit Interview"})


@role_required(User.Role.COMPANY)
@require_POST
def cancel(request, pk):
    interview = _own_interview(request, pk)
    interview.status = Interview.Status.CANCELLED
    interview.save(update_fields=["status", "updated_at"])
    application = interview.application
    notify(application.student.user, f"Interview cancelled: {application.job.title}",
           f"{application.job.company} cancelled the {interview.round_name} on {interview.date:%d %b %Y}.",
           reverse("interviews:my_schedule"), "warning")
    messages.success(request, "Interview cancelled. The student was notified.")
    return redirect("interviews:manage")


@role_required(User.Role.COMPANY)
@require_POST
def complete(request, pk):
    interview = _own_interview(request, pk)
    interview.status = Interview.Status.COMPLETED
    interview.save(update_fields=["status", "updated_at"])
    messages.success(request, "Interview marked as completed.")
    return redirect("interviews:manage")


# ---------------- Student ----------------

@role_required(User.Role.STUDENT)
def my_schedule(request):
    student = get_student(request.user)
    interviews = list(Interview.objects.filter(application__student=student)
                      .select_related("application__job__company__user"))
    now = timezone.now()
    upcoming = [i for i in interviews if i.status == Interview.Status.SCHEDULED and i.scheduled_at >= now]
    other = [i for i in interviews if i not in upcoming]
    return render(request, "interviews/my_schedule.html", {"upcoming": upcoming, "other": reversed(other)})