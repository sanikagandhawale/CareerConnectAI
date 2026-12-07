from django import forms

from .models import Company


class CompanyProfileForm(forms.ModelForm):
    name = forms.CharField(max_length=150, label="Company name")
    phone = forms.CharField(max_length=15, required=False, label="Phone")

    class Meta:
        model = Company
        fields = ["industry", "website", "location", "size", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    field_order = ["name", "phone", "industry", "website", "location", "size", "description"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["name"].initial = user.name
        self.fields["phone"].initial = user.phone
        for name, field in self.fields.items():
            css = "form-select" if name == "size" else "form-control"
            field.widget.attrs.update({"class": css})

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if phone and (not phone.isdigit() or not 10 <= len(phone) <= 15):
            raise forms.ValidationError("Enter a valid phone number (10-15 digits).")
        return phone

    def save(self, commit=True):
        company = super().save(commit=commit)
        user = company.user
        user.name = self.cleaned_data["name"]
        user.phone = self.cleaned_data["phone"]
        user.save(update_fields=["name", "phone", "updated_at"])
        return company