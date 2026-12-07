from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from applications.models import Application
from companies.models import Company
from jobs.models import Job
from notifications.models import Notification
from students.models import Student


class InterviewTests(TestCase):
    def setUp(self):
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        company = Company.objects.create(user=cu)
        su = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        student = Student.objects.create(user=su, department="CS", degree="B.Tech", cgpa=Decimal("8"))
        job = Job.objects.create(company=company, title="Dev", description="x", location="Pune")
        self.application = Application.objects.create(student=student, job=job)
        self.student_user = su
        self.client.login(username="c@x.com", password="pass12345")
        self.url = reverse("interviews:schedule", args=[self.application.pk])

    def data(self, **extra):
        day = timezone.localdate() + timedelta(days=3)
        base = {"round_name": "Technical", "date": str(day), "time": "10:30", "mode": "online",
                "meeting_link": "https://meet.example.com/abc", "venue": "", "instructions": ""}
        base.update(extra)
        return base

    def test_schedule_updates_status_and_notifies(self):
        self.client.post(self.url, self.data())
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.INTERVIEW)
        self.assertTrue(Notification.objects.filter(user=self.student_user, title__startswith="Interview scheduled").exists())

    def test_online_requires_link(self):
        response = self.client.post(self.url, self.data(meeting_link=""))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "meeting link is required")

    def test_past_date_rejected(self):
        past = str(timezone.localdate() - timedelta(days=1))
        response = self.client.post(self.url, self.data(date=past))
        self.assertContains(response, "must be scheduled in the future")