from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from companies.models import Company
from jobs.models import Job
from notifications.models import Notification
from students.models import Student

from .models import Application


class ApplicationFlowTests(TestCase):
    def setUp(self):
        self.cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        self.company = Company.objects.create(user=self.cu)
        other = User.objects.create_user("o@x.com", "o@x.com", "pass12345", name="Other", role="company")
        self.other_company = Company.objects.create(user=other)
        self.su = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        self.student = Student.objects.create(user=self.su, department="CS", degree="B.Tech", cgpa=Decimal("8"))
        self.job = Job.objects.create(company=self.company, title="Dev", description="x",
                                      location="Pune", min_cgpa=Decimal("7"))
        self.hard = Job.objects.create(company=self.company, title="Hard", description="x",
                                       location="Pune", min_cgpa=Decimal("9.9"))

    def test_eligible_student_can_apply(self):
        self.client.login(username="s@x.com", password="pass12345")
        self.client.post(reverse("applications:apply", args=[self.job.pk]))
        application = Application.objects.get(student=self.student, job=self.job)
        self.assertEqual(application.history.count(), 1)
        self.assertTrue(Notification.objects.filter(user=self.su).exists())
        self.assertTrue(Notification.objects.filter(user=self.cu).exists())

    def test_ineligible_student_cannot_apply(self):
        self.client.login(username="s@x.com", password="pass12345")
        self.client.post(reverse("applications:apply", args=[self.hard.pk]))
        self.assertFalse(Application.objects.filter(job=self.hard).exists())

    def test_duplicate_application_not_created(self):
        self.client.login(username="s@x.com", password="pass12345")
        url = reverse("applications:apply", args=[self.job.pk])
        self.client.post(url)
        self.client.post(url)
        self.assertEqual(Application.objects.filter(job=self.job).count(), 1)

    def test_company_updates_status_and_student_is_notified(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.login(username="c@x.com", password="pass12345")
        self.client.post(reverse("applications:update_status", args=[application.pk]),
                         {"status": "shortlisted", "note": "Good profile"})
        application.refresh_from_db()
        self.assertEqual(application.status, "shortlisted")
        self.assertEqual(application.history.count(), 1)
        self.assertTrue(Notification.objects.filter(user=self.su, title__startswith="Shortlisted").exists())

    def test_other_company_cannot_touch_application(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.login(username="o@x.com", password="pass12345")
        response = self.client.post(reverse("applications:update_status", args=[application.pk]),
                                    {"status": "selected"})
        self.assertEqual(response.status_code, 404)
        application.refresh_from_db()
        self.assertEqual(application.status, "applied")