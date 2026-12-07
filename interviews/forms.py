from datetime import datetime

from django import forms
from django.utils import timezone

from .models import Interview


class InterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = ["round_name", "date", "time", "mode", "meeting_link", "venue", "instructions"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "instructions": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {"meeting_link": "Meeting link (required for online)", "venue": "Venue (required for in-person)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css

    def clean(self):
        cleaned = super().clean()
        mode, date, time = cleaned.get("mode"), cleaned.get("date"), cleaned.get("time")
        if mode == Interview.Mode.ONLINE and not cleaned.get("meeting_link"):
            self.add_error("meeting_link", "A meeting link is required for online interviews.")
        if mode == Interview.Mode.IN_PERSON and not cleaned.get("venue", "").strip():
            self.add_error("venue", "A venue is required for in-person interviews.")
        if date and time and (not self.instance.pk or {"date", "time"} & set(self.changed_data)):
            if timezone.make_aware(datetime.combine(date, time)) < timezone.now():
                self.add_error("date", "The interview must be scheduled in the future.")
        return cleaned