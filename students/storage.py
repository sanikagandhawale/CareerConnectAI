import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_storage():
    """Same private folder used for resumes (outside the public media folder)."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def profile_picture_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in (".jpg", ".png", ".webp"):
        ext = ".jpg"
    return f"student_{instance.pk}/profile_{uuid.uuid4().hex}{ext}"