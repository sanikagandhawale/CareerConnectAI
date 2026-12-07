from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Education, Student

THIS_YEAR = date.today().year


class EducationTests(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user("s1@x.com", "s1@x.com", "pass12345", name="Student One", role="student")
        self.s1 = Student.objects.create(user=self.u1)
        self.u2 = User.objects.create_user("s2@x.com", "s2@x.com", "pass12345", name="Student Two", role="student")
        self.s2 = Student.objects.create(user=self.u2)
        self.client.login(username="s1@x.com", password="pass12345")

    def data(self, **extra):
        base = {
            "qualification": "B.Tech", "institution": "ABC College", "university": "SPPU",
            "stream": "Computer Science", "start_year": THIS_YEAR - 4, "passing_year": THIS_YEAR,
            "grade_type": "cgpa", "grade_value": "8.50", "status": "completed", "description": "",
        }
        base.update(extra)
        return base

    def make(self, student, **kw):
        defaults = dict(
            qualification="B.Tech", institution="ABC College", university="SPPU",
            start_year=THIS_YEAR - 4, passing_year=THIS_YEAR, grade_type="cgpa",
            grade_value=Decimal("8.5"), status="completed",
        )
        defaults.update(kw)
        return Education.objects.create(student=student, **defaults)

    def test_add_education(self):
        response = self.client.post(reverse("students:education_add"), self.data())
        self.assertRedirects(response, reverse("students:education"))
        record = Education.objects.get()
        self.assertEqual(record.student, self.s1)
        self.assertEqual(record.grade_display, "8.50 CGPA")

    def test_edit_education(self):
        record = self.make(self.s1)
        self.client.post(reverse("students:education_edit", args=[record.pk]),
                         self.data(institution="XYZ Institute", grade_value="9.00"))
        record.refresh_from_db()
        self.assertEqual(record.institution, "XYZ Institute")
        self.assertEqual(record.grade_value, Decimal("9.00"))

    def test_delete_education(self):
        record = self.make(self.s1)
        self.client.post(reverse("students:education_delete", args=[record.pk]))
        self.assertFalse(Education.objects.filter(pk=record.pk).exists())

    def test_cannot_edit_other_students_record(self):
        record = self.make(self.s2)
        url = reverse("students:education_edit", args=[record.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, self.data(institution="Hacked")).status_code, 404)
        record.refresh_from_db()
        self.assertEqual(record.institution, "ABC College")

    def test_cannot_delete_other_students_record(self):
        record = self.make(self.s2)
        response = self.client.post(reverse("students:education_delete", args=[record.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Education.objects.filter(pk=record.pk).exists())

    def test_list_shows_only_own_records(self):
        self.make(self.s1, institution="Mine College")
        self.make(self.s2, institution="Secret College")
        response = self.client.get(reverse("students:education"))
        self.assertContains(response, "Mine College")
        self.assertNotContains(response, "Secret College")

    def test_login_required(self):
        self.client.logout()
        response = self.client.get(reverse("students:education"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_company_user_is_redirected(self):
        User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        self.client.logout()
        self.client.login(username="c@x.com", password="pass12345")
        response = self.client.get(reverse("students:education"))
        self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)

    def test_passing_year_before_start_rejected(self):
        response = self.client.post(reverse("students:education_add"),
                                    self.data(start_year=THIS_YEAR, passing_year=THIS_YEAR - 2))
        self.assertContains(response, "cannot be earlier than the start year")
        self.assertEqual(Education.objects.count(), 0)

    def test_completed_with_future_year_rejected(self):
        response = self.client.post(reverse("students:education_add"),
                                    self.data(passing_year=THIS_YEAR + 2, status="completed"))
        self.assertContains(response, "cannot have a future passing year")

    def test_duplicate_rejected(self):
        self.make(self.s1)
        response = self.client.post(reverse("students:education_add"), self.data())
        self.assertContains(response, "already added")
        self.assertEqual(Education.objects.count(), 1)