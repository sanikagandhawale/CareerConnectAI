from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Student

PAGES = [
    "students:dashboard", "students:profile", "students:education", "students:skills",
    "resumes:upload", "jobs:search", "matching:recommendations",
    "matching:skill_gap", "applications:my_list", "notifications:list",
    "interviews:my_schedule", "students:settings",
]


class StudentNavigationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        Student.objects.create(user=self.user)
        self.client.login(username="s@x.com", password="pass12345")

    def test_every_sidebar_page_loads(self):
        for name in PAGES:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_sidebar_items_and_no_external_jobs(self):
        response = self.client.get(reverse("students:dashboard"))
        for label in ["Dashboard", "My Profile", "Education", "My Resume", "Recommended Jobs",
                      "My Applications", "Notifications", "Interviews", "Settings"]:
            self.assertContains(response, label)
        self.assertNotContains(response, "LinkedIn Jobs")
        self.assertContains(response, "sidebar-profile")

    def test_active_item_is_highlighted(self):
        response = self.client.get(reverse("matching:recommendations"))
        self.assertContains(response, 'class="active"><i class="bi bi-stars"')

    def test_password_change_keeps_session(self):
        new = "N3w!Strong#Pass"
        self.client.post(reverse("students:settings"), {
            "old_password": "pass12345", "new_password1": new, "new_password2": new})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new))
        self.assertEqual(self.client.get(reverse("students:dashboard")).status_code, 200)