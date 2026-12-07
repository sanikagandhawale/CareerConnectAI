from django import forms

from .validators import validate_pdf


class ResumeUploadForm(forms.Form):
    file = forms.FileField(
        label="Resume (PDF only, max 5 MB)",
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": "application/pdf,.pdf"}),
    )

    def clean_file(self):
        return validate_pdf(self.cleaned_data["file"])