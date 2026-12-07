from django.urls import reverse

from notifications.services import notify

STATUS_MESSAGES = {
    "under_review": "Your application is now under review.",
    "shortlisted": "Congratulations! You have been shortlisted.",
    "rejected": "Unfortunately, your application was not selected to move forward.",
    "interview_scheduled": "An interview has been scheduled for you.",
    "selected": "Congratulations! You have been selected for this role.",
}
STATUS_KINDS = {"shortlisted": "success", "selected": "success", "rejected": "warning"}


def notify_applied(application):
    job, student = application.job, application.student
    notify(
        student.user, f"Application submitted: {job.title}",
        f"Your application for {job.title} at {job.company} was submitted successfully.",
        reverse("applications:detail", args=[application.pk]), "success",
    )
    notify(
        job.company.user, f"New application for {job.title}",
        f"{student.user.name} applied for {job.title}.",
        reverse("applications:candidate", args=[application.pk]), "info",
    )


def notify_status_change(application):
    job, student = application.job, application.student
    text = STATUS_MESSAGES.get(application.status, f"Status changed to {application.get_status_display()}.")
    notify(
        student.user, f"{application.get_status_display()}: {job.title}",
        f"{job.company} updated your application for {job.title}. {text}",
        reverse("applications:detail", args=[application.pk]),
        STATUS_KINDS.get(application.status, "info"),
    )