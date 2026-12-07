from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from companies.models import Company
from students.models import Skill, Student, StudentSkill

from .models import Job, JobSkill


class FindJobsFilterTests(TestCase):
    def setUp(self):
        cu = User.objects.create_user("c@x.com", "c@x.com", "pass12345", name="Acme",
                                      role="company", is_approved=True)
        self.company = Company.objects.create(user=cu)
        su = User.objects.create_user("s@x.com", "s@x.com", "pass12345", name="Stu", role="student")
        self.student = Student.objects.create(
            user=su, department="Computer Science", degree="B.Tech", cgpa=Decimal("8.0"))
        self.skill = {n: Skill.objects.create(name=n) for n in ("Python", "Django", "MySQL", "Java", "JavaScript")}
        StudentSkill.objects.create(student=self.student, skill=self.skill["Python"])
        self.client.login(username="s@x.com", password="pass12345")
        self.url = reverse("jobs:search")

    def job(self, title="Dev", location="Pune", job_type="full_time", skills=("Python",), **kw):
        job = Job.objects.create(company=self.company, title=title, description="x",
                                 location=location, job_type=job_type, **kw)
        for name in skills:
            JobSkill.objects.create(job=job, skill=self.skill[name])
        return job

    def titles(self, **params):
        response = self.client.get(self.url, params)
        return sorted(j.title for j in response.context["page"])

    def test_location_options_come_from_database_without_duplicates(self):
        self.job("A", "Pune")
        self.job("B", "pune ")
        self.job("C", "Mumbai")
        self.job("D", "Goa", is_active=False)
        response = self.client.get(self.url)
        self.assertEqual(response.context["location_options"], ["Mumbai", "Pune"])
        self.assertContains(response, "All Locations")
        self.job("E", "Nagpur")
        self.assertIn("Nagpur", self.client.get(self.url).context["location_options"])

    def test_location_filter(self):
        self.job("A", "Pune")
        self.job("B", "Mumbai")
        self.assertEqual(self.titles(location="Mumbai"), ["B"])
        self.assertEqual(self.titles(location=""), ["A", "B"])

    def test_keyword_options_come_from_titles_and_skills(self):
        self.job("Backend Developer", skills=("Python", "Django"))
        response = self.client.get(self.url)
        self.assertEqual(response.context["title_options"], ["Backend Developer"])
        self.assertEqual(response.context["skill_options"], ["Django", "Python"])

    def test_keyword_title_and_skill_filter(self):
        self.job("Backend Developer", skills=("Python",))
        self.job("Web Designer", skills=("JavaScript",))
        self.assertEqual(self.titles(q="Backend Developer"), ["Backend Developer"])
        self.assertEqual(self.titles(q="JavaScript"), ["Web Designer"])

    def test_skill_selection_is_exact(self):
        self.job("Java Job", skills=("Java",))
        self.job("JS Job", skills=("JavaScript",))
        self.assertEqual(self.titles(q="Java"), ["Java Job"])

    def test_job_types_including_part_time(self):
        self.job("Full", job_type="full_time")
        self.job("Part", job_type="part_time")
        self.job("Intern", job_type="internship")
        self.assertEqual(self.titles(job_type="part_time"), ["Part"])
        self.assertEqual(self.titles(job_type="internship"), ["Intern"])
        self.assertEqual(self.titles(job_type="full_time"), ["Full"])
        self.assertEqual(self.titles(), ["Full", "Intern", "Part"])

    def test_company_can_create_part_time_job(self):
        self.client.logout()
        self.client.login(username="c@x.com", password="pass12345")
        response = self.client.post(reverse("jobs:create"), {
            "title": "PT Role", "description": "x", "location": "  Goa ", "job_type": "part_time",
            "openings": 1, "min_cgpa": "0", "eligible_departments": "", "eligible_qualifications": "",
            "extra_skills": "Python", "package_lpa": "", "deadline": ""})
        self.assertRedirects(response, reverse("jobs:manage"))
        job = Job.objects.get(title="PT Role")
        self.assertEqual((job.job_type, job.location), ("part_time", "Goa"))

    def test_eligible_only_uses_backend_rules(self):
        self.job("Easy", skills=("Python",))
        self.job("Hard", skills=("Python",), min_cgpa=Decimal("9"))
        self.assertEqual(self.titles(), ["Easy", "Hard"])
        self.assertEqual(self.titles(eligible="1"), ["Easy"])

    def test_fifty_percent_threshold_is_inclusive(self):
        self.job("Half", skills=("Python", "Django"))                 # 50% -> eligible
        self.job("Third", skills=("Python", "Django", "MySQL"))        # 33% -> not eligible
        self.assertEqual(self.titles(eligible="1"), ["Half"])
        self.assertEqual(self.titles(), ["Half", "Third"])

    def test_selected_filters_are_preserved(self):
        self.job("A", "Pune", skills=("Python",))
        response = self.client.get(self.url, {"q": "Python", "location": "Pune", "job_type": "full_time", "eligible": "1"})
        self.assertEqual((response.context["q"], response.context["location"],
                          response.context["job_type"], response.context["eligible_only"]),
                         ("Python", "Pune", "full_time", True))
        self.assertContains(response, 'value="Pune" selected')
        self.assertContains(response, 'value="full_time" selected')
        self.assertContains(response, "checked")