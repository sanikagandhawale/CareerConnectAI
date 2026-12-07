import re
from django.db.models import Q
from django.utils import timezone

from matching.skill_matching import match_skills

from .models import Job

# Minimum skill-match percentage to be eligible. 50% or above = eligible, below 50% = not eligible.
MIN_SKILL_MATCH_PERCENT = 50


def visible_jobs():
    """Active jobs of approved companies (deadline not checked)."""
    return (
        Job.objects.filter(is_active=True, company__user__is_approved=True, company__user__is_active=True)
        .select_related("company__user")
        .prefetch_related("job_skills__skill")
    )


def open_jobs():
    """Visible jobs that are still accepting applications."""
    today = timezone.localdate()
    return visible_jobs().filter(Q(deadline__isnull=True) | Q(deadline__gte=today))


def _norm(value):
    value = re.sub(r"\(.*?\)", " ", value.lower())   # "Information Technology (IT)" -> "information technology"
    value = value.replace(".", "")                   # "B.E." -> "be"
    return " ".join(value.split())


def _split(text):
    return [_norm(part) for part in text.split(",") if part.strip()]


def skill_match_percent(student, job, owned=None):
    """Skill match % of the student for the job, or None if the job lists no required skills.

    `owned` can be a set of the student's skill names (lowercase) to avoid repeated queries.
    Only skills from the student's profile and resume count. Profile links are never used.
    """
    required = [js.skill.name for js in job.job_skills.all()]
    if not required:
        return None
    if owned is None:
        from matching.services import student_skill_map   # lazy import avoids a circular import
        owned = set(student_skill_map(student))
    return match_skills(required, owned)["percent"]


def check_eligibility(student, job, check_open=True, owned=None):
    """Mandatory eligibility. Returns (is_eligible, [reasons])."""
    reasons = []

    if check_open and not job.is_open:
        reasons.append("This job is closed for applications.")

    if student.cgpa is None:
        reasons.append("Add your CGPA in your profile.")
    elif student.cgpa < job.min_cgpa:
        reasons.append(f"Minimum CGPA required is {job.min_cgpa}; your CGPA is {student.cgpa}.")

    departments = _split(job.eligible_departments)
    if departments:
        if not student.department:
            reasons.append("Add your department in your profile.")
        elif _norm(student.department) not in departments:
            reasons.append(f"Open only to these departments: {job.eligible_departments}.")

    qualifications = _split(job.eligible_qualifications)
    if qualifications:
        if not student.degree:
            reasons.append("Add your degree in your profile.")
        elif _norm(student.degree) not in qualifications:
            reasons.append(f"Open only to these qualifications: {job.eligible_qualifications}.")

    percent = skill_match_percent(student, job, owned)
    if percent is not None and percent < MIN_SKILL_MATCH_PERCENT:
        reasons.append(
            f"Your skill match is {percent:g}%, but at least {MIN_SKILL_MATCH_PERCENT}% is required. "
            "Add skills or upload your resume.")

    return (not reasons, reasons)