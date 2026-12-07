from django.conf import settings
from django.db import models


class Company(models.Model):
    class Size(models.TextChoices):
        SMALL = "1-50", "1-50 employees"
        MEDIUM = "51-500", "51-500 employees"
        LARGE = "501-5000", "501-5000 employees"
        ENTERPRISE = "5000+", "5000+ employees"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="company_profile"
    )
    industry = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    size = models.CharField(max_length=10, choices=Size.choices, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "companies"

    def __str__(self):
        return self.user.name or self.user.username

    def completion_items(self):
        u = self.user
        return {
            "Company name": bool(u.name),
            "Phone": bool(u.phone),
            "Industry": bool(self.industry),
            "Website": bool(self.website),
            "Location": bool(self.location),
            "Company size": bool(self.size),
            "Description": bool(self.description),
        }

    @property
    def completion_percent(self):
        items = self.completion_items()
        return round(100 * sum(items.values()) / len(items))

    @property
    def missing_items(self):
        return [label for label, done in self.completion_items().items() if not done]