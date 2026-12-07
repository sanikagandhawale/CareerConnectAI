from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Student

THIS_YEAR = date.today().year


class ProfileFieldTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        self.student = Student.objects.create(user=self.user)
        self.url = reverse("students:profile")
        self.client.login(username="s@x.com", password="pass12345")

    def data(self, **extra):
        base = {"name": "Stu", "phone": "9876543210", "college": "ABC College",
                "department": "Computer Science", "degree": "B.Tech",
                "graduation_year": str(THIS_YEAR + 1), "cgpa": "8.25", "experience_years": "1",
                "career_interests": "Backend Developer", "linkedin_url": "", "github_url": ""}
        base.update(extra)
        return base

    def test_dropdowns_are_selects_and_email_read_only(self):
        response = self.client.get(self.url)
        for name in ("department", "degree", "graduation_year"):
            self.assertContains(response, f'<select name="{name}"')
        self.assertContains(response, "Back Office Operations")
        self.assertContains(response, "Information Technology (IT)")
        self.assertContains(response, "Diploma")
        self.assertContains(response, 's@x.com')
        self.assertContains(response, "disabled")
        self.assertContains(response, f'value="{THIS_YEAR}"')

    def test_save_all_fields(self):
        self.assertRedirects(self.client.post(self.url, self.data(department="Human Resources", degree="MBA")), self.url)
        self.student.refresh_from_db()
        self.assertEqual((self.student.department, self.student.degree), ("Human Resources", "MBA"))
        self.assertEqual(self.student.graduation_year, THIS_YEAR + 1)
        self.assertEqual(str(self.student.cgpa), "8.25")

    def test_values_appear_when_editing(self):
        self.client.post(self.url, self.data())
        response = self.client.get(self.url)
        self.assertContains(response, 'value="Computer Science" selected')
        self.assertContains(response, 'value="B.Tech" selected')
        self.assertContains(response, f'value="{THIS_YEAR + 1}" selected')

    def test_invalid_choices_rejected(self):
        for field, bad in (("department", "Astrology"), ("degree", "PhD in Magic"),
                           ("graduation_year", "1900"), ("graduation_year", "2100"),
                           ("graduation_year", "abc")):
            with self.subTest(field=field, value=bad):
                response = self.client.post(self.url, self.data(**{field: bad}))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Select a valid choice")

    def test_year_is_optional(self):
        self.assertRedirects(self.client.post(self.url, self.data(graduation_year="", department="", degree="")), self.url)
        self.student.refresh_from_db()
        self.assertIsNone(self.student.graduation_year)

    def test_legacy_values_are_preserved(self):
        Student.objects.filter(pk=self.student.pk).update(
            department="Legacy Dept", degree="Old Degree", graduation_year=2005)
        response = self.client.get(self.url)
        self.assertContains(response, 'value="Legacy Dept" selected')
        self.assertContains(response, 'value="Old Degree" selected')
        self.assertContains(response, 'value="2005" selected')
        self.client.post(self.url, self.data(department="Legacy Dept", degree="Old Degree", graduation_year="2005"))
        self.student.refresh_from_db()
        self.assertEqual((self.student.department, self.student.graduation_year), ("Legacy Dept", 2005))

    def test_old_text_matches_dropdown_ignoring_case(self):
        Student.objects.filter(pk=self.student.pk).update(department="computer science", degree="b.tech")
        form = self.client.get(self.url).context["form"]
        self.assertEqual(form["department"].value(), "Computer Science")
        self.assertEqual(form["degree"].value(), "B.Tech")

    def test_links_still_optional_and_validated(self):
        self.assertRedirects(self.client.post(self.url, self.data()), self.url)
        response = self.client.post(self.url, self.data(github_url="javascript:alert(1)"))
        self.assertEqual(response.status_code, 200)