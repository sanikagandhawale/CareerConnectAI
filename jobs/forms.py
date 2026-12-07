from django import forms
from django.utils import timezone

from students.models import Skill

from .models import Job, JobSkill


class JobForm(forms.ModelForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(), required=False,
        label="Required skills (from skill database)",
        widget=forms.SelectMultiple(attrs={"size": 10}),
        help_text="Hold Ctrl (Cmd on Mac) to select several skills.",
    )
    extra_skills = forms.CharField(
        required=False, label="Other required skills",
        help_text="Comma separated. New skills are added to the skill database.",
    )

    class Meta:
        model = Job
        fields = [
            "title", "description", "location", "job_type", "package_lpa", "openings",
            "min_cgpa", "eligible_departments", "eligible_qualifications", "deadline",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css
        if self.instance.pk:
            self.fields["skills"].initial = self.instance.required_skills.all()

    def clean_deadline(self):
        deadline = self.cleaned_data.get("deadline")
        unchanged = self.instance.pk and self.instance.deadline == deadline
        if deadline and deadline < timezone.localdate() and not unchanged:
            raise forms.ValidationError("Deadline cannot be in the past.")
        return deadline

    def clean_extra_skills(self):
        names, seen = [], set()
        for part in self.cleaned_data.get("extra_skills", "").split(","):
            name = " ".join(part.split())
            if not name:
                continue
            if len(name) > 60:
                raise forms.ValidationError("Each skill name must be 60 characters or fewer.")
            if name.lower() not in seen:
                seen.add(name.lower())
                names.append(name)
        return names

    def clean(self):
        cleaned = super().clean()
        if "extra_skills" in cleaned and not cleaned.get("skills") and not cleaned.get("extra_skills"):
            self.add_error("skills", "Select or enter at least one required skill.")
        return cleaned

    def save_skills(self, job):
        skills = set(self.cleaned_data.get("skills") or [])
        for name in self.cleaned_data.get("extra_skills", []):
            skill = Skill.objects.filter(name__iexact=name).first() or Skill.objects.create(name=name)
            skills.add(skill)
        job.job_skills.exclude(skill__in=skills).delete()
        for skill in skills:
            JobSkill.objects.get_or_create(job=job, skill=skill)
            
    def clean_location(self):
        return " ".join(self.cleaned_data["location"].split())