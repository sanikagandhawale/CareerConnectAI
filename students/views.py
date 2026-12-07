from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User

from .forms import SkillAddForm, StudentProfileForm
from .models import Skill, Student, StudentSkill
from applications.models import Application
from jobs.eligibility import check_eligibility, open_jobs
from django.utils import timezone

from interviews.models import Interview
from matching.services import recommend_jobs


def get_student(user):
    return Student.objects.get_or_create(user=user)[0]

@role_required(User.Role.STUDENT)
def dashboard(request):
    student = get_student(request.user)
    recs, hidden = recommend_jobs(student)
    applications = student.applications.select_related("job__company__user")
    context = {
        "student": student,
        "completion": student.completion_percent,
        "missing": student.missing_items,
        "skills": student.student_skills.select_related("skill"),
        "total_jobs": len(recs) + hidden,
        "eligible_jobs": len(recs),
        "applied_count": applications.count(),
        "shortlisted_count": applications.filter(status=Application.Status.SHORTLISTED).count(),
        "upcoming_interviews": Interview.objects.filter(
            application__student=student, status=Interview.Status.SCHEDULED,
            date__gte=timezone.localdate()).count(),
        "best_match": recs[0]["percent"] if recs else None,
        "top_recs": recs[:3],
        "recent_applications": applications[:5],
    }
    return render(request, "students/dashboard.html", context)


@role_required(User.Role.STUDENT)
def profile(request):
    student = get_student(request.user)          # always the logged-in student's own profile
    form = StudentProfileForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated successfully.")
        return redirect("students:profile")
    saved = Student.objects.get(pk=student.pk)   # what is really stored, not unsaved form input
    return render(request, "students/profile.html", {"form": form, "student": saved})

@role_required(User.Role.STUDENT)
def skills(request):
    student = get_student(request.user)
    form = SkillAddForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        name = form.cleaned_data["name"]
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name, category=form.cleaned_data["category"])
        _, created = StudentSkill.objects.get_or_create(student=student, skill=skill)
        if created:
            messages.success(request, f"Added skill: {skill.name}")
        else:
            messages.info(request, f"You already have {skill.name} in your skills.")
        return redirect("students:skills")
    context = {
        "form": form,
        "student_skills": student.student_skills.select_related("skill"),
        "skill_options": Skill.objects.values_list("name", flat=True),
    }
    return render(request, "students/skills.html", context)


@role_required(User.Role.STUDENT)
@require_POST
def skill_remove(request, pk):
    student = get_student(request.user)
    link = get_object_or_404(StudentSkill, pk=pk, student=student)  # only own skills
    name = link.skill.name
    link.delete()
    messages.success(request, f"Removed skill: {name}")
    return redirect("students:skills")