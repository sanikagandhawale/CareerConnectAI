from django.conf import settings
from django.db import models


class AdminProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="admin_profile")
    designation = models.CharField(max_length=100, blank=True, default="Training & Placement Officer")
    institution = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.name or self.user.username


class SystemSettings(models.Model):
    """Single-row table holding global settings."""
    site_name = models.CharField(max_length=100, default="CareerConnect AI")
    contact_email = models.EmailField(default="support@careerconnect.local")
    allow_student_registration = models.BooleanField(default=True)
    allow_company_registration = models.BooleanField(default=True)
    max_applications_per_student = models.PositiveIntegerField(default=0, help_text="0 means unlimited.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "system settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        return "System settings"