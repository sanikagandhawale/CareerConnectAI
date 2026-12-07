from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from accounts.models import User


@role_required(User.Role.STUDENT)
def settings_view(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "form-control"
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)     # keeps the student logged in
        messages.success(request, "Your password was changed.")
        return redirect("students:settings")
    return render(request, "students/settings.html", {"form": form})