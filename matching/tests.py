from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from companies.models import Company
from jobs.models import Job, JobSkill
from students.models import Skill, Student, StudentSkill

from .services import compute_match, rank_applicants, recommend_jobs, student_skill_map


class MatchingTests(TestCase):
    def setUp(self):
        self.py, self.dj, self.sql = [Skill.objects.create(name=n) for n in ("Python", "Django", "MySQL")]
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme", role="company")
        self.company = Company.objects.create(user=cu)
        self.job = Job.objects.create(company=self.company, title="Backend Dev", description="python django api",
                                      location="Pune", min_cgpa=Decimal("7"))
        for skill in (self.py, self.dj, self.sql):
            JobSkill.objects.create(job=self.job, skill=skill)
        self.hard = Job.objects.create(company=self.company, title="Senior", description="x",
                                       location="Pune", min_cgpa=Decimal("9.5"))
        JobSkill.objects.create(job=self.hard, skill=self.py)
        self.student = self.make_student("s1@x.com", [self.py, self.dj])

    def make_student(self, email, skills):
        user = User.objects.create_user(email, email, "pass12345", name=email, role="student")
        student = Student.objects.create(user=user, department="CS", degree="B.Tech", cgpa=Decimal("8.0"))
        for skill in skills:
            StudentSkill.objects.create(student=student, skill=skill)
        return student

    def test_match_percentage_formula(self):
        match = compute_match(student_skill_map(self.student), self.job)
        self.assertEqual(match["percent"], 66.7)
        self.assertEqual(match["missing"], ["MySQL"])

    def test_ineligible_jobs_never_recommended(self):
        recs, hidden = recommend_jobs(self.student)
        self.assertEqual([r["job"].pk for r in recs], [self.job.pk])
        self.assertEqual(hidden, 1)

    def test_ranking_puts_best_match_first(self):
        from applications.models import Application
        strong = self.make_student("s2@x.com", [self.py, self.dj, self.sql])
        Application.objects.create(student=self.student, job=self.job)
        Application.objects.create(student=strong, job=self.job)
        rows = rank_applicants(self.job, "match")
        self.assertEqual(rows[0]["student"].pk, strong.pk)
        self.assertEqual(rows[0]["percent"], 100.0)
        self.assertEqual(rows[0]["rank"], 1)