from django import forms

from .models import SystemSettings


class SystemSettingsForm(forms.ModelForm):
    class Meta:
        model = SystemSettings
        fields = ["site_name", "contact_email", "allow_student_registration",
                  "allow_company_registration", "max_applications_per_student"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-check-input" if isinstance(field.widget, forms.CheckboxInput) else "form-control"
            field.widget.attrs["class"] = css


class BroadcastForm(forms.Form):
    audience = forms.ChoiceField(
        choices=[("all", "All users"), ("student", "Students only"), ("company", "Approved companies only")],
        widget=forms.Select(attrs={"class": "form-select"}))
    title = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    message = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={"class": "form-control", "rows": 4}))
    send_email = forms.BooleanField(required=False, label="Also send by email",
                                    widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))