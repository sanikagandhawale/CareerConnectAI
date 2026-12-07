from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from jobs.eligibility import check_eligibility
from jobs.models import Job
from students.models import Student
from accounts.models import User

from accounts.management.commands.seed_maharashtra_demo import COMPANIES, PASSWORD, STUDENTS, student_email

COMPANY_EMAILS = [v[1] for v in COMPANIES.values()]
STUDENT_EMAILS = [student_email(n) for n, *_ in STUDENTS]

def seed():
    call_command("seed_maharashtra_demo", stdout=StringIO())


class SeedDemoTests(TestCase):
    def test_counts_and_approval(self):
        seed()
        companies = User.objects.filter(email__in=COMPANY_EMAILS)
        self.assertEqual(companies.count(), 10)
        self.assertEqual(companies.filter(is_approved=True, is_active=True).count(), 10)
        self.assertEqual(User.objects.filter(email__in=STUDENT_EMAILS, role="student").count(), 15)
        self.assertEqual(Job.objects.count(), 40)

    def test_safe_to_run_twice(self):
        seed()
        seed()
        self.assertEqual(User.objects.filter(email__in=COMPANY_EMAILS + STUDENT_EMAILS).count(), 25)
        self.assertEqual(Job.objects.count(), 40)

    def test_existing_account_is_not_overwritten(self):
        User.objects.create_user(STUDENT_EMAILS[0], STUDENT_EMAILS[0], "keep-me-123", name="Existing", role="student")
        seed()
        user = User.objects.get(email=STUDENT_EMAILS[0])
        self.assertTrue(user.check_password("keep-me-123"))
        self.assertEqual(user.name, "Existing")

    def test_job_types_and_locations(self):
        seed()
        types = set(Job.objects.values_list("job_type", flat=True))
        self.assertEqual(types, {"full_time", "part_time", "internship"})
        locations = set(Job.objects.values_list("location", flat=True))
        for city in ("Pune", "Mumbai", "Nagpur", "Nashik", "Chhatrapati Sambhajinagar",
                     "Thane", "Navi Mumbai", "Kolhapur", "Remote"):
            self.assertIn(city, locations)

    def test_student_profiles_valid(self):
        seed()
        for student in Student.objects.filter(user__email__in=STUDENT_EMAILS):
            student.full_clean()
        self.assertTrue(Student.objects.filter(user__email__in=STUDENT_EMAILS, linkedin_url__isnull=True).exists())

    def test_logins_work(self):
        seed()
        self.assertTrue(self.client.login(username=STUDENT_EMAILS[0], password=PASSWORD))
        self.client.logout()
        self.assertTrue(self.client.login(username=COMPANY_EMAILS[0], password=PASSWORD))
        self.assertEqual(self.client.get(reverse("companies:dashboard")).status_code, 200)

    def test_find_jobs_dropdowns_and_filters(self):
        seed()
        self.client.login(username=STUDENT_EMAILS[0], password=PASSWORD)
        response = self.client.get(reverse("jobs:search"))
        self.assertIn("Kolhapur", response.context["location_options"])
        self.assertIn("Remote", response.context["location_options"])
        self.assertIn("Python Developer", response.context["title_options"])
        self.assertIn("Django", response.context["skill_options"])
        part = self.client.get(reverse("jobs:search"), {"job_type": "part_time"})
        self.assertTrue(all(j.job_type == "part_time" for j in part.context["page"]))
        self.assertGreater(part.context["page"].paginator.count, 0)

    def test_eligibility_and_fifty_percent_rule(self):
        seed()
        aarav = Student.objects.get(user__email=STUDENT_EMAILS[0])
        python_job = Job.objects.get(title="Python Developer", company__user__email="hr@maharashtratech.demo")
        office_job = Job.objects.get(title="Back Office Executive")
        self.assertTrue(check_eligibility(aarav, python_job)[0])
        eligible, reasons = check_eligibility(aarav, office_job)   # 0% skill match
        self.assertFalse(eligible)
        self.assertTrue(any("skill match" in r for r in reasons))

    def test_apply_works_for_seeded_student(self):
        seed()
        self.client.login(username=STUDENT_EMAILS[0], password=PASSWORD)
        job = Job.objects.get(title="Python Developer", company__user__email="hr@maharashtratech.demo")
        self.client.post(reverse("applications:apply", args=[job.pk]))
        self.assertTrue(job.applications.filter(student__user__email=STUDENT_EMAILS[0]).exists())
        
    def test_old_demo_accounts_are_renamed_not_duplicated(self):
        from accounts.models import User
        User.objects.create_user("hr@maharashtratech.demo", "hr@maharashtratech.demo", "keep-123",
                                 name="Maharashtra Tech Solutions", role="company", is_approved=True)
        seed()
        self.assertFalse(User.objects.filter(email="hr@maharashtratech.demo").exists())
        renamed = User.objects.get(email=COMPANY_EMAILS[0])
        self.assertTrue(renamed.check_password("keep-123"))
        self.assertEqual(User.objects.filter(role="company", email__in=COMPANY_EMAILS).count(), 10)