from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User

from .forms import EducationForm
from .models import Education
from .views import get_student


@role_required(User.Role.STUDENT)
def education_list(request):
    student = get_student(request.user)
    return render(request, "students/education_list.html", {"educations": student.educations.all()})


@role_required(User.Role.STUDENT)
def education_add(request):
    student = get_student(request.user)
    form = EducationForm(request.POST or None, student=student)
    if request.method == "POST" and form.is_valid():
        education = form.save(commit=False)
        education.student = student            # always the logged-in student
        education.save()
        messages.success(request, "Education details added.")
        return redirect("students:education")
    return render(request, "students/education_form.html", {"form": form, "heading": "Add Education"})


@role_required(User.Role.STUDENT)
def education_edit(request, pk):
    student = get_student(request.user)
    education = get_object_or_404(Education, pk=pk, student=student)   # other students' records give 404
    form = EducationForm(request.POST or None, instance=education, student=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Education details updated.")
        return redirect("students:education")
    return render(request, "students/education_form.html", {"form": form, "heading": "Edit Education"})


@role_required(User.Role.STUDENT)
@require_POST
def education_delete(request, pk):
    student = get_student(request.user)
    education = get_object_or_404(Education, pk=pk, student=student)
    education.delete()
    messages.success(request, "Education record deleted.")
    return redirect("students:education")