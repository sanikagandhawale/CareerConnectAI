from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from companies.models import Company
from students.models import Student

from .eligibility import check_eligibility
from .models import Job


class EligibilityTests(TestCase):
    def setUp(self):
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        self.company = Company.objects.create(user=cu)
        su = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        self.student = Student.objects.create(
            user=su, department="Computer Science", degree="B.Tech", cgpa=Decimal("7.50"))

    def make_job(self, **kw):
        defaults = dict(company=self.company, title="Dev", description="x", location="Pune")
        defaults.update(kw)
        return Job.objects.create(**defaults)

    def test_eligible(self):
        job = self.make_job(min_cgpa=Decimal("7.0"), eligible_departments="computer science, it")
        self.assertTrue(check_eligibility(self.student, job)[0])

    def test_low_cgpa_not_eligible(self):
        job = self.make_job(min_cgpa=Decimal("8.0"))
        self.assertFalse(check_eligibility(self.student, job)[0])

    def test_wrong_department_not_eligible(self):
        job = self.make_job(eligible_departments="Mechanical")
        self.assertFalse(check_eligibility(self.student, job)[0])

    def test_closed_job_not_eligible(self):
        job = self.make_job(is_active=False)
        self.assertFalse(check_eligibility(self.student, job)[0])