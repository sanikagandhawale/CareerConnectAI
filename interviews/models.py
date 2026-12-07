from datetime import datetime

from django.db import models
from django.utils import timezone

from applications.models import Application


class Interview(models.Model):
    class Mode(models.TextChoices):
        ONLINE = "online", "Online"
        IN_PERSON = "in_person", "In person"
        PHONE = "phone", "Phone"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interviews")
    round_name = models.CharField(max_length=60, default="Interview")
    date = models.DateField()
    time = models.TimeField()
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.ONLINE)
    meeting_link = models.URLField(blank=True)
    venue = models.CharField(max_length=200, blank=True)
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return f"{self.round_name}: {self.application}"

    @property
    def scheduled_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.time))

    @property
    def is_upcoming(self):
        return self.status == self.Status.SCHEDULED and self.scheduled_at >= timezone.now()

    @property
    def location_text(self):
        if self.mode == self.Mode.ONLINE:
            return f"Meeting link: {self.meeting_link}"
        if self.mode == self.Mode.IN_PERSON:
            return f"Venue: {self.venue}"
        return "Phone interview. The company will call you."