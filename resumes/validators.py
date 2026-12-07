from django import forms
from django.conf import settings


def validate_pdf(uploaded):
    max_bytes = settings.RESUME_MAX_SIZE_MB * 1024 * 1024
    if not uploaded.name.lower().endswith(".pdf"):
        raise forms.ValidationError("Only PDF files are allowed.")
    if uploaded.size == 0:
        raise forms.ValidationError("The uploaded file is empty.")
    if uploaded.size > max_bytes:
        raise forms.ValidationError(f"File is too large. Maximum size is {settings.RESUME_MAX_SIZE_MB} MB.")
    header = uploaded.read(5)
    uploaded.seek(0)
    if header != b"%PDF-":
        raise forms.ValidationError("This file is not a valid PDF document.")
    return uploaded