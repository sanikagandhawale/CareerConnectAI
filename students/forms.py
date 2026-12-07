from django import forms
from datetime import date
from .models import Education, Skill, Student
from .validators import validate_profile_image, clean_profile_link
from .choices import DEGREE_CHOICES, DEPARTMENT_CHOICES, choices_with_current, year_choices

class StudentProfileForm(forms.ModelForm):
    name = forms.CharField(max_length=150, label="Full name")
    phone = forms.CharField(max_length=15, required=False, label="Phone")
    department = forms.ChoiceField(choices=[], required=False, label="Department")
    degree = forms.ChoiceField(choices=[], required=False, label="Degree")
    graduation_year = forms.TypedChoiceField(
        choices=[], coerce=int, empty_value=None, required=False, label="Graduation year")
    linkedin_url = forms.CharField(
        required=False, max_length=200, label="LinkedIn Profile",
        widget=forms.TextInput(attrs={"placeholder": "https://www.linkedin.com/in/your-profile",
                                      "inputmode": "url", "autocomplete": "off"}),
        help_text="Optional. Clear the box and save to remove your link.")
    github_url = forms.CharField(
        required=False, max_length=200, label="GitHub Profile",
        widget=forms.TextInput(attrs={"placeholder": "https://github.com/your-username",
                                      "inputmode": "url", "autocomplete": "off"}),
        help_text="Optional. Clear the box and save to remove your link.")

    class Meta:
        model = Student
        fields = ["college", "department", "degree", "graduation_year", "cgpa",
                  "experience_years", "career_interests", "linkedin_url", "github_url"]
        labels = {"cgpa": "CGPA (out of 10)", "experience_years": "Work experience (years)"}

    field_order = ["name", "phone", "college", "department", "degree", "graduation_year", "cgpa",
                   "experience_years", "career_interests", "linkedin_url", "github_url"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["name"].initial = user.name
        self.fields["phone"].initial = user.phone

        for name, choices, blank in (("department", DEPARTMENT_CHOICES, "Select department"),
                                     ("degree", DEGREE_CHOICES, "Select degree")):
            options, selected = choices_with_current(choices, getattr(self.instance, name), blank)
            self.fields[name].choices = options
            self.initial[name] = selected

        year = self.instance.graduation_year
        self.fields["graduation_year"].choices = year_choices(year)
        self.initial["graduation_year"] = str(year) if year else ""

        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.update({"class": css})
        self.fields["cgpa"].widget.attrs.update({"step": "0.01", "min": "0", "max": "10"})
        self.fields["experience_years"].widget.attrs.update({"min": "0", "max": "50"})

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if phone and (not phone.isdigit() or not 10 <= len(phone) <= 15):
            raise forms.ValidationError("Enter a valid phone number (10-15 digits).")
        return phone

    def clean_career_interests(self):
        from matching.skill_matching import parse_skill_list
        return ", ".join(parse_skill_list(self.cleaned_data.get("career_interests", "")))[:255]

    def clean_linkedin_url(self):
        return clean_profile_link(self.cleaned_data.get("linkedin_url"), "linkedin")

    def clean_github_url(self):
        return clean_profile_link(self.cleaned_data.get("github_url"), "github")

    def save(self, commit=True):
        student = super().save(commit=commit)
        user = student.user
        user.name = self.cleaned_data["name"]
        user.phone = self.cleaned_data["phone"]
        user.save(update_fields=["name", "phone", "updated_at"])
        return student

class SkillAddForm(forms.Form):
    name = forms.CharField(
        max_length=60,
        widget=forms.TextInput(attrs={"class": "form-control", "list": "skill-options",
                                      "placeholder": "e.g. Python", "autocomplete": "off"}),
    )
    category = forms.ChoiceField(
        choices=Skill.Category.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if len(name) < 2:
            raise forms.ValidationError("Skill name is too short.")
        return name
    

class EducationForm(forms.ModelForm):
    class Meta:
        model = Education
        fields = [
            "qualification", "institution", "university", "stream",
            "start_year", "passing_year", "grade_type", "grade_value", "status", "description",
        ]
        labels = {
            "university": "University / Board name",
            "grade_type": "Score type",
            "grade_value": "Percentage or CGPA",
            "status": "Education status",
            "passing_year": "Passing year (expected if pursuing)",
        }
        widgets = {
            "start_year": forms.NumberInput(attrs={"min": 1980, "max": 2100, "placeholder": "e.g. 2021"}),
            "passing_year": forms.NumberInput(attrs={"min": 1980, "max": 2100, "placeholder": "e.g. 2025"}),
            "grade_value": forms.NumberInput(attrs={"step": "0.01", "min": "0", "placeholder": "e.g. 8.50"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, student, **kwargs):
        super().__init__(*args, **kwargs)
        self.student = student
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css

    def clean(self):
        cleaned = super().clean()
        this_year = date.today().year
        start, end = cleaned.get("start_year"), cleaned.get("passing_year")
        status = cleaned.get("status")

        if start and start > this_year:
            self.add_error("start_year", "Start year cannot be in the future.")
        if start and end and end < start:
            self.add_error("passing_year", "Passing year cannot be earlier than the start year.")
        if end and status == Education.Status.COMPLETED and end > this_year:
            self.add_error(
                "passing_year",
                "A completed qualification cannot have a future passing year. "
                "Choose 'Currently pursuing' instead.",
            )

        value, grade_type = cleaned.get("grade_value"), cleaned.get("grade_type")
        if value is not None and grade_type:
            limit = 100 if grade_type == Education.GradeType.PERCENTAGE else 10
            if value < 0 or value > limit:
                self.add_error("grade_value", f"Enter a value between 0 and {limit}.")

        qualification, institution = cleaned.get("qualification"), cleaned.get("institution")
        if qualification and institution and start:
            duplicates = Education.objects.filter(
                student=self.student, qualification__iexact=qualification,
                institution__iexact=institution, start_year=start,
            )
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise forms.ValidationError(
                    "You have already added this qualification for this institution and start year.")
        return cleaned
    
class ProfilePictureForm(forms.Form):
    picture = forms.FileField(
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"})
    )

    def clean_picture(self):
        return validate_profile_image(self.cleaned_data["picture"])