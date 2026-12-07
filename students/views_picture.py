from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from applications.models import Application

from .forms import ProfilePictureForm
from .models import Student
from .views import get_student

CONTENT_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


@role_required(User.Role.STUDENT)
@require_POST
def picture_upload(request):
    student = get_student(request.user)
    form = ProfilePictureForm(request.POST, request.FILES)
    if form.is_valid():
        old_name = student.profile_picture.name
        storage = student.profile_picture.storage
        student.profile_picture = form.cleaned_data["picture"]
        student.save(update_fields=["profile_picture", "updated_at"])
        if old_name and old_name != student.profile_picture.name:
            storage.delete(old_name)           # remove the replaced file
        messages.success(request, "Profile picture updated.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("students:profile")


@role_required(User.Role.STUDENT)
@require_POST
def picture_remove(request):
    student = get_student(request.user)
    if student.profile_picture:
        student.profile_picture.delete(save=False)
        student.save(update_fields=["profile_picture", "updated_at"])
        messages.success(request, "Profile picture removed.")
    return redirect("students:profile")


@login_required
def picture_serve(request, pk):
    """Owner, admin, or a company the student applied to may view the picture."""
    student = get_object_or_404(Student, pk=pk)
    user = request.user
    allowed = (
        user.role == User.Role.ADMIN
        or student.user_id == user.pk
        or (user.role == User.Role.COMPANY and Application.objects.filter(
            student=student, job__company__user=user).exists())
    )
    if not allowed or not student.profile_picture:
        raise Http404()
    content_type = CONTENT_TYPES.get(Path(student.profile_picture.name).suffix.lower())
    if not content_type:
        raise Http404()
    response = FileResponse(student.profile_picture.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, max-age=3600"
    return response