from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from applications.models import Application
from students.models import StudentSkill
from students.views import get_student

from .forms import ResumeUploadForm
from .models import Resume
from .services import process_resume


@role_required(User.Role.STUDENT)
def upload(request):
    student = get_student(request.user)
    resume = Resume.objects.filter(student=student).first()
    form = ResumeUploadForm(request.POST or None, request.FILES or None)

    if request.method == "POST" and form.is_valid():
        uploaded = form.cleaned_data["file"]
        if resume:                               # re-upload: replace the old file
            resume.file.delete(save=False)
            resume.file = uploaded
            resume.original_name = uploaded.name[:255]
            resume.status = Resume.Status.PENDING
            resume.save()
        else:
            resume = Resume.objects.create(student=student, file=uploaded, original_name=uploaded.name[:255])

        if process_resume(resume):
            count = resume.result.skills_found
            messages.success(request, f"Resume analysed. {count} skill(s) were extracted.")
            return redirect("resumes:analysis")
        messages.error(request, resume.error_message)
        return redirect("resumes:upload")

    return render(request, "resumes/upload.html", {"form": form, "resume": resume})


@role_required(User.Role.STUDENT)
def analysis(request):
    student = get_student(request.user)
    resume = Resume.objects.filter(student=student).first()
    if resume is None:
        messages.info(request, "Upload your resume first.")
        return redirect("resumes:upload")
    resume_skills = student.student_skills.filter(source=StudentSkill.Source.RESUME).select_related("skill")
    context = {
        "resume": resume,
        "result": getattr(resume, "result", None),
        "technical": [s for s in resume_skills if s.skill.category == "technical"],
        "soft": [s for s in resume_skills if s.skill.category == "soft"],
    }
    return render(request, "resumes/analysis.html", context)


@role_required(User.Role.STUDENT)
@require_POST
def delete(request):
    student = get_student(request.user)
    resume = get_object_or_404(Resume, student=student)
    resume.file.delete(save=False)
    student.student_skills.filter(source=StudentSkill.Source.RESUME).delete()
    resume.delete()
    messages.success(request, "Resume deleted. Skills extracted from it were removed.")
    return redirect("resumes:upload")


def download(request, pk):
    """Protected download: owner student, admin, or a company the student applied to."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    resume = get_object_or_404(Resume.objects.select_related("student__user"), pk=pk)
    user = request.user
    allowed = (
        user.role == User.Role.ADMIN
        or resume.student.user_id == user.pk
        or (user.role == User.Role.COMPANY and Application.objects.filter(
            student=resume.student, job__company__user=user).exists())
    )
    if not allowed:
        raise Http404()
    return FileResponse(resume.file.open("rb"), content_type="application/pdf", filename=resume.original_name)