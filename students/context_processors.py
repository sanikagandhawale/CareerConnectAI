from django.urls import reverse

from .models import Student


def student_avatar(request):
    """Provides avatar_url (or '') and avatar_initial for logged-in students."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or getattr(user, "role", "") != "student":
        return {}
    student = Student.objects.filter(user=user).only("id", "profile_picture", "updated_at").first()
    url = ""
    if student and student.profile_picture:
        version = int(student.updated_at.timestamp())          # cache-busting after a change
        url = f"{reverse('students:profile_picture', args=[student.pk])}?v={version}"
    return {"avatar_url": url, "avatar_initial": (user.name or user.username or "?")[:1].upper()}