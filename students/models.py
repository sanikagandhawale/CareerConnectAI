
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .storage import private_storage, profile_picture_path
from .validators import (
    safe_profile_link,
    validate_github_url,
    validate_linkedin_url,
)


class Skill(models.Model):
    """The central skill database."""

    class Category(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        SOFT = "soft", "Soft"

    name = models.CharField(max_length=60, unique=True)
    category = models.CharField(
        max_length=10,
        choices=Category.choices,
        default=Category.TECHNICAL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Student(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )

    college = models.CharField(max_length=150, blank=True)
    department = models.CharField(max_length=100, blank=True)
    degree = models.CharField(max_length=100, blank=True)

    graduation_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(2000),
            MaxValueValidator(2100),
        ],
    )

    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(10),
        ],
    )

    profile_picture = models.ImageField(
        upload_to=profile_picture_path,
        storage=private_storage(),
        null=True,
        blank=True,
    )

    experience_years = models.PositiveSmallIntegerField(
        "work experience (years)",
        default=0,
        validators=[MaxValueValidator(50)],
    )

    career_interests = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma separated, e.g. Backend Developer, Data Analyst.",
    )

    # Optional professional profile links
    linkedin_url = models.URLField(
        "LinkedIn profile",
        max_length=200,
        blank=True,
        null=True,
        validators=[validate_linkedin_url],
    )

    github_url = models.URLField(
        "GitHub profile",
        max_length=200,
        blank=True,
        null=True,
        validators=[validate_github_url],
    )

    skills = models.ManyToManyField(
        Skill,
        through="StudentSkill",
        related_name="students",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.name or self.user.username

    @property
    def linkedin_link(self):
        return safe_profile_link(self.linkedin_url, "linkedin")

    @property
    def github_link(self):
        return safe_profile_link(self.github_url, "github")

    def completion_items(self):
        u = self.user

        return {
            "Full name": bool(u.name),
            "Phone": bool(u.phone),
            "College": bool(self.college),
            "Department": bool(self.department),
            "Degree": bool(self.degree),
            "Graduation year": self.graduation_year is not None,
            "CGPA": self.cgpa is not None,
            "At least one skill": self.student_skills.exists(),
        }

    @property
    def completion_percent(self):
        items = self.completion_items()
        return round(100 * sum(items.values()) / len(items))

    @property
    def missing_items(self):
        return [
            label
            for label, done in self.completion_items().items()
            if not done
        ]


class StudentSkill(models.Model):

    class Source(models.TextChoices):
        MANUAL = "manual", "Added manually"
        RESUME = "resume", "Extracted from resume"

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="student_skills",
    )

    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="student_links",
    )

    source = models.CharField(
        max_length=10,
        choices=Source.choices,
        default=Source.MANUAL,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "skill")
        ordering = ["skill__name"]

    def __str__(self):
        return f"{self.student} - {self.skill}"


class Education(models.Model):

    class GradeType(models.TextChoices):
        PERCENTAGE = "percentage", "Percentage"
        CGPA = "cgpa", "CGPA (out of 10)"

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        PURSUING = "pursuing", "Currently pursuing"

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="educations",
    )

    qualification = models.CharField(
        "qualification / degree",
        max_length=120,
    )

    institution = models.CharField(
        "institution / college name",
        max_length=150,
    )

    university = models.CharField(
        "university / board name",
        max_length=150,
        blank=True,
    )

    stream = models.CharField(
        "stream / specialization",
        max_length=100,
        blank=True,
    )

    start_year = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1980),
            MaxValueValidator(2100),
        ],
    )

    passing_year = models.PositiveSmallIntegerField(
        help_text="Expected year if you are still pursuing.",
        validators=[
            MinValueValidator(1980),
            MaxValueValidator(2100),
        ],
    )

    grade_type = models.CharField(
        max_length=10,
        choices=GradeType.choices,
        default=GradeType.CGPA,
    )

    grade_value = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        "education status",
        max_length=10,
        choices=Status.choices,
        default=Status.COMPLETED,
    )

    description = models.TextField(
        blank=True,
        max_length=1000,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-passing_year", "-start_year", "-id"]
        verbose_name_plural = "education records"

        constraints = [
            models.CheckConstraint(
                check=models.Q(
                    passing_year__gte=models.F("start_year")
                ),
                name="edu_passing_year_gte_start_year",
            ),
            models.UniqueConstraint(
                fields=[
                    "student",
                    "qualification",
                    "institution",
                    "start_year",
                ],
                name="edu_unique_per_student",
            ),
        ]

    def __str__(self):
        return f"{self.qualification} - {self.institution}"

    @property
    def grade_display(self):
        if self.grade_value is None:
            return ""

        if self.grade_type == self.GradeType.CGPA:
            return f"{self.grade_value} CGPA"

        return f"{self.grade_value}%"
