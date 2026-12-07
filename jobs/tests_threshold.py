from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from applications.models import Application
from companies.models import Company
from matching.services import recommend_jobs
from students.models import Skill, Student, StudentSkill

from .eligibility import MIN_SKILL_MATCH_PERCENT, check_eligibility
from .models import Job, JobSkill


class SkillThresholdTests(TestCase):
    """Student owns Python and Django."""

    def setUp(self):
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme",
                                      role="company", is_approved=True)
        self.company = Company.objects.create(user=cu)
        su = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        self.student = Student.objects.create(
            user=su, department="Computer Science", degree="B.Tech", cgpa=Decimal("8.0"))
        self.skill = {n: Skill.objects.create(name=n) for n in ("Python", "Django", "MySQL", "Docker", "Go")}
        for name in ("Python", "Django"):
            StudentSkill.objects.create(student=self.student, skill=self.skill[name])

    def job(self, required, **kw):
        job = Job.objects.create(company=self.company, title="Dev", description="x", location="Pune", **kw)
        for name in required:
            JobSkill.objects.create(job=job, skill=self.skill[name])
        return job

    def test_threshold_is_50(self):
        self.assertEqual(MIN_SKILL_MATCH_PERCENT, 50)

    def test_exactly_50_is_eligible(self):
        self.assertTrue(check_eligibility(self.student, self.job(["Python", "Docker"]))[0])

    def test_above_50_is_eligible(self):
        self.assertTrue(check_eligibility(self.student, self.job(["Python", "Django", "MySQL"]))[0])

    def test_below_50_is_not_eligible(self):
        eligible, reasons = check_eligibility(self.student, self.job(["Python", "MySQL", "Docker"]))
        self.assertFalse(eligible)
        self.assertTrue(any("skill match" in r for r in reasons))

    def test_40_percent_is_not_eligible(self):
        job = self.job(["Python", "Django", "MySQL", "Docker", "Go"])
        self.assertFalse(check_eligibility(self.student, job)[0])

    def test_job_without_required_skills_not_blocked(self):
        self.assertTrue(check_eligibility(self.student, self.job([]))[0])

    def test_student_without_skills_not_eligible(self):
        self.student.student_skills.all().delete()
        self.assertFalse(check_eligibility(self.student, self.job(["Python"]))[0])

    def test_cgpa_still_enforced_with_full_match(self):
        eligible, reasons = check_eligibility(
            self.student, self.job(["Python", "Django"], min_cgpa=Decimal("9")))
        self.assertFalse(eligible)
        self.assertTrue(any("CGPA" in r for r in reasons))

    def test_department_still_enforced_with_full_match(self):
        job = self.job(["Python", "Django"], eligible_departments="Mechanical")
        self.assertFalse(check_eligibility(self.student, job)[0])

    def test_profile_links_do_not_grant_eligibility(self):
        self.student.student_skills.all().delete()
        Student.objects.filter(pk=self.student.pk).update(
            linkedin_url="https://www.linkedin.com/in/stu-dent", github_url="https://github.com/stu-dent")
        self.student.refresh_from_db()
        self.assertFalse(check_eligibility(self.student, self.job(["Python", "Django"]))[0])

    def test_apply_blocked_below_50(self):
        job = self.job(["Python", "MySQL", "Docker"])
        self.client.login(username="s@x.com", password="pass12345")
        self.client.post(reverse("applications:apply", args=[job.pk]))
        self.assertFalse(Application.objects.filter(job=job).exists())

    def test_apply_allowed_at_50(self):
        job = self.job(["Python", "Docker"])
        self.client.login(username="s@x.com", password="pass12345")
        self.client.post(reverse("applications:apply", args=[job.pk]))
        self.assertTrue(Application.objects.filter(job=job, student=self.student).exists())

    def test_recommendations_hide_jobs_below_50(self):
        low = self.job(["Python", "MySQL", "Docker"])
        ok = self.job(["Python", "Django", "MySQL"])
        recs, hidden = recommend_jobs(self.student)
        self.assertEqual([r["job"].pk for r in recs], [ok.pk])
        self.assertEqual(hidden, 1)
        self.assertNotIn(low.pk, [r["job"].pk for r in recs])