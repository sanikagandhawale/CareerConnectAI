from django.conf import settings
from django.db import models

from jobs.models import Job
from students.models import Student


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        UNDER_REVIEW = "under_review", "Under Review"
        SHORTLISTED = "shortlisted", "Shortlisted"
        REJECTED = "rejected", "Rejected"
        INTERVIEW = "interview_scheduled", "Interview Scheduled"
        SELECTED = "selected", "Selected"

    # Statuses a company can set by hand. "Interview Scheduled" is set by the interview module (Phase 6).
    COMPANY_STATUSES = [Status.UNDER_REVIEW, Status.SHORTLISTED, Status.REJECTED, Status.SELECTED]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.APPLIED)
    cover_note = models.TextField(blank=True, max_length=1000)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "job")
        ordering = ["-applied_at"]

    def __str__(self):
        return f"{self.student} -> {self.job.title}"

    @property
    def badge_class(self):
        return {
            "applied": "badge-info",
            "under_review": "badge-pending",
            "shortlisted": "badge-approved",
            "rejected": "badge-rejected",
            "interview_scheduled": "badge-info",
            "selected": "badge-approved",
        }[self.status]


class ApplicationHistory(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="history")
    status = models.CharField(max_length=20, choices=Application.Status.choices)
    note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "application history"

    def __str__(self):
        return f"{self.application} - {self.status}"