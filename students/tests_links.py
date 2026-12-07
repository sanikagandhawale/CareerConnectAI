from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Student

LI = "https://www.linkedin.com/in/jane-doe"
GH = "https://github.com/octocat"


class ProfileLinkTests(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user("s1@x.com", "s1@x.com", "pass12345", name="Student One", role="student")
        self.s1 = Student.objects.create(user=self.u1)
        self.u2 = User.objects.create_user("s2@x.com", "s2@x.com", "pass12345", name="Student Two", role="student")
        self.s2 = Student.objects.create(user=self.u2)
        self.url = reverse("students:profile")
        self.client.login(username="s1@x.com", password="pass12345")

    def data(self, **extra):
        base = {"name": "Student One", "phone": "", "college": "", "department": "", "degree": "",
                "graduation_year": "", "cgpa": "", "experience_years": 0, "career_interests": "",
                "linkedin_url": "", "github_url": ""}
        base.update(extra)
        return base

    def save(self, **extra):
        return self.client.post(self.url, self.data(**extra))

    def reload(self):
        self.s1.refresh_from_db()
        return self.s1

    # ---- optional ----
    def test_save_without_linkedin(self):
        response = self.save(github_url=GH)
        self.assertRedirects(response, self.url)
        self.assertFalse(self.reload().linkedin_url)
        self.assertEqual(self.s1.github_url, GH)

    def test_save_without_github(self):
        response = self.save(linkedin_url=LI)
        self.assertRedirects(response, self.url)
        self.assertFalse(self.reload().github_url)
        self.assertEqual(self.s1.linkedin_url, LI)

    def test_save_with_no_links_at_all(self):
        self.assertRedirects(self.save(), self.url)
        self.assertFalse(self.reload().linkedin_url)
        self.assertFalse(self.s1.github_url)

    def test_student_can_be_created_without_links(self):
        self.s1.full_clean()   # model validation also accepts empty links

    # ---- add / update / remove ----
    def test_save_both_links(self):
        self.save(linkedin_url=LI, github_url=GH)
        self.reload()
        self.assertEqual((self.s1.linkedin_url, self.s1.github_url), (LI, GH))

    def test_update_linkedin(self):
        self.save(linkedin_url=LI)
        self.save(linkedin_url="https://www.linkedin.com/in/new-name")
        self.assertEqual(self.reload().linkedin_url, "https://www.linkedin.com/in/new-name")

    def test_update_github(self):
        self.save(github_url=GH)
        self.save(github_url="https://github.com/new-user")
        self.assertEqual(self.reload().github_url, "https://github.com/new-user")

    def test_remove_either_link(self):
        self.save(linkedin_url=LI, github_url=GH)
        self.save(linkedin_url="", github_url=GH)
        self.reload()
        self.assertFalse(self.s1.linkedin_url)
        self.assertEqual(self.s1.github_url, GH)
        self.save(linkedin_url="", github_url="")
        self.assertFalse(self.reload().github_url)

    def test_scheme_is_added_and_subdomains_allowed(self):
        self.save(linkedin_url="linkedin.com/in/jane-doe", github_url="https://www.github.com/octocat/")
        self.reload()
        self.assertEqual(self.s1.linkedin_url, "https://linkedin.com/in/jane-doe")
        self.assertEqual(self.s1.github_url, "https://www.github.com/octocat/")
        self.save(linkedin_url="https://in.linkedin.com/in/jane-doe/?trk=abc")
        self.assertEqual(self.reload().linkedin_url, "https://in.linkedin.com/in/jane-doe/?trk=abc")

    # ---- invalid ----
    def test_invalid_linkedin_rejected(self):
        for bad in ["not a link", "https://example.com/in/jane-doe", "https://www.linkedin.com/company/acme",
                    "https://evil-linkedin.com/in/jane-doe", "https://linkedin.com.evil.com/in/jane-doe",
                    "https://www.linkedin.com/in/jane doe"]:
            with self.subTest(url=bad):
                response = self.save(linkedin_url=bad)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "valid LinkedIn profile link")
                self.assertFalse(self.reload().linkedin_url)

    def test_invalid_github_rejected(self):
        for bad in ["https://gitlab.com/octocat", "https://github.com/", "https://github.com/octocat/hello-world",
                    "https://github.com.evil.com/octocat", "https://notgithub.com/octocat", "hello world"]:
            with self.subTest(url=bad):
                response = self.save(github_url=bad)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "valid GitHub profile link")
                self.assertFalse(self.reload().github_url)

    def test_unsafe_schemes_rejected(self):
        unsafe = ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,hello", "ftp://github.com/octocat",
                  "http://github.com/octocat", "https://user:pass@github.com/octocat"]
        for bad in unsafe:
            with self.subTest(url=bad):
                response = self.save(github_url=bad)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(self.reload().github_url)
        for bad in ["javascript:alert(1)", "http://www.linkedin.com/in/jane-doe", "vbscript:msgbox(1)"]:
            with self.subTest(url=bad):
                response = self.save(linkedin_url=bad)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(self.reload().linkedin_url)
        self.assertContains(self.save(linkedin_url="javascript:alert(1)"), "starts with https://")

    # ---- other students ----
    def test_post_only_changes_own_profile(self):
        Student.objects.filter(pk=self.s2.pk).update(
            linkedin_url="https://www.linkedin.com/in/student-two", github_url="https://github.com/student-two")
        self.save(linkedin_url=LI, github_url=GH, id=self.s2.pk, student=self.s2.pk, user=self.u2.pk)
        self.s2.refresh_from_db()
        self.assertEqual(self.s2.linkedin_url, "https://www.linkedin.com/in/student-two")
        self.assertEqual(self.s2.github_url, "https://github.com/student-two")
        self.assertEqual(self.reload().linkedin_url, LI)

    def test_anonymous_and_company_cannot_change_links(self):
        Student.objects.filter(pk=self.s2.pk).update(github_url="https://github.com/student-two")
        self.client.logout()
        response = self.client.post(self.url, self.data(github_url=GH))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])
        User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company", is_approved=True)
        self.client.login(username="c@x.com", password="pass12345")
        response = self.client.post(self.url, self.data(github_url=GH))
        self.assertRedirects(response, reverse("accounts:dashboard"), fetch_redirect_response=False)
        self.s2.refresh_from_db()
        self.assertEqual(self.s2.github_url, "https://github.com/student-two")

    # ---- display ----
    def test_saved_links_are_shown_and_open_in_new_tab(self):
        self.save(linkedin_url=LI, github_url=GH)
        response = self.client.get(self.url)
        self.assertContains(response, f'href="{LI}"')
        self.assertContains(response, f'href="{GH}"')
        self.assertContains(response, 'target="_blank"')
        self.assertContains(response, 'rel="noopener noreferrer"')
        self.assertContains(response, "bi-linkedin")
        self.assertContains(response, "bi-github")

    def test_missing_links_show_not_added_yet(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Not added yet", count=2)
        self.assertContains(response, "https://www.linkedin.com/in/your-profile")
        self.assertContains(response, "https://github.com/your-username")
        self.assertContains(response, "(Optional)")

    def test_unsafe_stored_value_is_never_rendered_as_link(self):
        Student.objects.filter(pk=self.s1.pk).update(linkedin_url="javascript:alert(1)")
        response = self.client.get(self.url)
        self.assertNotContains(response, 'href="javascript:')
        self.assertContains(response, "Not added yet")

    # ---- existing features still reachable ----
    def test_education_and_picture_still_work(self):
        self.save(linkedin_url=LI, github_url=GH)
        self.assertEqual(self.client.get(reverse("students:education")).status_code, 200)
        self.assertEqual(self.client.get(reverse("students:education_add")).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(reverse("students:profile_picture", args=[self.s1.pk])).status_code, 404)