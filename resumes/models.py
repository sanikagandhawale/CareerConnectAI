import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from students.models import Student


def private_storage():
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def resume_upload_path(instance, filename):
    # Random file name: the original name is never used on disk
    return f"student_{instance.student_id}/{uuid.uuid4().hex}.pdf"


class Resume(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="resume")
    file = models.FileField(upload_to=resume_upload_path, storage=private_storage)
    original_name = models.CharField(max_length=255)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Resume of {self.student}"


class ResumeScreeningResult(models.Model):
    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="result")
    extracted_text = models.TextField()
    page_count = models.PositiveIntegerField(default=0)
    word_count = models.PositiveIntegerField(default=0)
    detected_email = models.CharField(max_length=254, blank=True)
    detected_phone = models.CharField(max_length=20, blank=True)
    detected_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    sections_found = models.CharField(max_length=255, blank=True)
    skills_found = models.PositiveIntegerField(default=0)
    processed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Screening result for {self.resume}"

    @property
    def section_list(self):
        return [s for s in self.sections_found.split(",") if s]