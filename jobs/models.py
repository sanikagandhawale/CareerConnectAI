from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone

from companies.models import Company
from students.models import Skill


class Job(models.Model):
    class JobType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        INTERNSHIP = "internship", "Internship"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=120)
    description = models.TextField()
    location = models.CharField(max_length=100)
    job_type = models.CharField(max_length=12, choices=JobType.choices, default=JobType.FULL_TIME)
    package_lpa = models.DecimalField(
        "package (LPA)", max_digits=6, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0)],
    )
    openings = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    min_cgpa = models.DecimalField(
        "minimum CGPA", max_digits=4, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    eligible_departments = models.CharField(
        max_length=255, blank=True,
        help_text="Comma separated, e.g. Computer Science, Information Technology. Leave blank for all departments.",
    )
    eligible_qualifications = models.CharField(
        max_length=255, blank=True,
        help_text="Comma separated, e.g. B.Tech, BE, MCA. Leave blank for all qualifications.",
    )
    deadline = models.DateField(null=True, blank=True)
    required_skills = models.ManyToManyField(Skill, through="JobSkill", related_name="jobs")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.company}"

    @property
    def is_open(self):
        return self.is_active and (self.deadline is None or self.deadline >= timezone.localdate())


class JobSkill(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="job_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="job_links")

    class Meta:
        unique_together = ("job", "skill")
        ordering = ["skill__name"]

    def __str__(self):
        return f"{self.job.title} requires {self.skill.name}"