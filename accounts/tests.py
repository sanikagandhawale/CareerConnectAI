from django.test import TestCase
from django.urls import reverse

from adminportal.models import SystemSettings

from .models import User

STRONG = "Str0ng!Pass99"


class AuthAndRoleTests(TestCase):
    def register_student(self, email="s@x.com"):
        return self.client.post(reverse("accounts:register_student"), {
            "name": "Stu", "email": email, "phone": "9876543210", "password1": STRONG, "password2": STRONG})

    def test_student_registration_creates_profile_and_logs_in(self):
        response = self.register_student()
        self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)
        user = User.objects.get(email="s@x.com")
        self.assertEqual(user.role, "student")
        self.assertTrue(hasattr(user, "student_profile"))
        self.assertTrue(user.notifications.exists())

    def test_duplicate_email_rejected(self):
        self.register_student()
        self.client.logout()
        response = self.register_student()
        self.assertContains(response, "already exists")

    def test_weak_password_rejected(self):
        response = self.client.post(reverse("accounts:register_student"), {
            "name": "Stu", "email": "w@x.com", "phone": "", "password1": "12345678", "password2": "12345678"})
        self.assertEqual(User.objects.filter(email="w@x.com").count(), 0)
        self.assertEqual(response.status_code, 200)

    def test_company_cannot_login_until_approved(self):
        self.client.post(reverse("accounts:register_company"), {
            "name": "Acme", "email": "c@x.com", "phone": "", "password1": STRONG, "password2": STRONG})
        denied = self.client.post(reverse("accounts:login"), {"email": "c@x.com", "password": STRONG})
        self.assertContains(denied, "awaiting admin approval")
        User.objects.filter(email="c@x.com").update(is_approved=True)
        ok = self.client.post(reverse("accounts:login"), {"email": "c@x.com", "password": STRONG})
        self.assertRedirects(ok, reverse("accounts:dashboard"), fetch_redirect_response=False)

    def test_role_based_access(self):
        self.register_student()
        for name in ("companies:dashboard", "adminportal:dashboard", "jobs:manage"):
            response = self.client.get(reverse(name))
            self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)

    def test_anonymous_redirected_to_login(self):
        response = self.client.get(reverse("students:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_registration_can_be_closed_by_admin_setting(self):
        settings_row = SystemSettings.load()
        settings_row.allow_student_registration = False
        settings_row.save()
        response = self.client.get(reverse("accounts:register_student"))
        self.assertRedirects(response, reverse("accounts:home"), fetch_redirect_response=False)

    def test_login_lockout_after_repeated_failures(self):
        self.register_student()
        self.client.logout()
        for _ in range(5):
            self.client.post(reverse("accounts:login"), {"email": "s@x.com", "password": "wrong"})
        response = self.client.post(reverse("accounts:login"), {"email": "s@x.com", "password": STRONG})
        self.assertContains(response, "Too many failed login attempts")