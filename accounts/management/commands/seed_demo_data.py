from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from applications.models import Application, ApplicationHistory
from companies.models import Company
from jobs.models import Job, JobSkill
from students.models import Skill, Student, StudentSkill

PASSWORD = "Demo@12345"

COMPANIES = [
    ("hr@technova.demo", "TechNova Solutions", "Software", "Pune"),
    ("hr@datawise.demo", "DataWise Analytics", "Analytics", "Bengaluru"),
    ("hr@webcraft.demo", "WebCraft Studio", "Web Development", "Mumbai"),
]
STUDENTS = [
    ("aarav@student.demo", "Aarav Sharma", "Computer Science", "B.Tech", "8.6", ["Python", "Django", "MySQL", "HTML", "CSS", "Git", "Communication"]),
    ("diya@student.demo", "Diya Patel", "Computer Science", "B.Tech", "9.1", ["Python", "Machine Learning", "Pandas", "SQL", "Data Analysis", "Teamwork"]),
    ("kabir@student.demo", "Kabir Singh", "Information Technology", "B.Tech", "7.4", ["Java", "Spring Boot", "MySQL", "Git"]),
    ("meera@student.demo", "Meera Nair", "Information Technology", "B.Tech", "8.0", ["JavaScript", "React", "HTML", "CSS", "Node.js"]),
    ("rohan@student.demo", "Rohan Gupta", "Electronics", "B.Tech", "6.8", ["C", "Excel", "Communication"]),
    ("sana@student.demo", "Sana Khan", "Computer Science", "MCA", "8.9", ["Python", "Django", "Docker", "AWS", "Git", "MongoDB"]),
    ("vikram@student.demo", "Vikram Rao", "Computer Science", "B.Tech", "7.1", ["HTML", "CSS", "JavaScript"]),
    ("anya@student.demo", "Anya Iyer", "Information Technology", "B.Tech", "9.4", ["Python", "SQL", "Power BI", "Excel", "Data Analysis", "Communication"]),
]
JOBS = [
    ("hr@technova.demo", "Python Backend Developer", "Build REST APIs and internal tools with Django and MySQL.", "Pune", "7.00", "7.5",
     "Computer Science, Information Technology", "B.Tech, MCA", ["Python", "Django", "MySQL", "Git"]),
    ("hr@technova.demo", "Java Developer Trainee", "Work on enterprise services using Spring Boot.", "Pune", "5.50", "7.0",
     "Computer Science, Information Technology", "B.Tech", ["Java", "Spring Boot", "MySQL"]),
    ("hr@datawise.demo", "Data Analyst", "Analyse business data and build dashboards.", "Bengaluru", "6.50", "7.5",
     "", "", ["Python", "SQL", "Power BI", "Excel", "Data Analysis"]),
    ("hr@datawise.demo", "Machine Learning Engineer", "Train and deploy ML models.", "Bengaluru", "12.00", "8.5",
     "Computer Science", "B.Tech, MCA", ["Python", "Machine Learning", "Pandas", "SQL"]),
    ("hr@webcraft.demo", "Frontend Developer", "Build responsive web interfaces.", "Mumbai", "6.00", "7.0",
     "Computer Science, Information Technology", "B.Tech", ["HTML", "CSS", "JavaScript", "React"]),
]
APPLICATIONS = [  # (student email, job title, status)
    ("aarav@student.demo", "Python Backend Developer", "shortlisted"),
    ("sana@student.demo", "Python Backend Developer", "under_review"),
    ("diya@student.demo", "Machine Learning Engineer", "applied"),
    ("anya@student.demo", "Data Analyst", "selected"),
    ("meera@student.demo", "Frontend Developer", "applied"),
    ("kabir@student.demo", "Java Developer Trainee", "rejected"),
]


class Command(BaseCommand):
    help = f"Create demo admin, companies, students, jobs and applications (password for all: {PASSWORD})"

    def handle(self, *args, **options):
        call_command("seed_skills")

        if not User.objects.filter(email="admin@careerconnect.demo").exists():
            User.objects.create_superuser("admin@careerconnect.demo", "admin@careerconnect.demo", PASSWORD,
                                          name="TPO Admin")

        companies = {}
        for email, name, industry, location in COMPANIES:
            user = User.objects.filter(email=email).first() or User.objects.create_user(
                email, email, PASSWORD, name=name, role=User.Role.COMPANY, is_approved=True)
            company, _ = Company.objects.get_or_create(user=user, defaults={
                "industry": industry, "location": location, "size": "51-500",
                "description": f"{name} is a growing {industry.lower()} company."})
            companies[email] = company

        students = {}
        for email, name, dept, degree, cgpa, skills in STUDENTS:
            user = User.objects.filter(email=email).first() or User.objects.create_user(
                email, email, PASSWORD, name=name, role=User.Role.STUDENT, phone="9876543210")
            student, _ = Student.objects.get_or_create(user=user, defaults={
                "college": "Demo Institute of Technology", "department": dept, "degree": degree,
                "graduation_year": timezone.localdate().year + 1, "cgpa": Decimal(cgpa)})
            for skill_name in skills:
                skill = Skill.objects.filter(name__iexact=skill_name).first()
                if skill:
                    StudentSkill.objects.get_or_create(student=student, skill=skill)
            students[email] = student

        jobs = {}
        for c_email, title, desc, location, package, cgpa, depts, quals, skills in JOBS:
            job, created = Job.objects.get_or_create(company=companies[c_email], title=title, defaults={
                "description": desc, "location": location, "package_lpa": Decimal(package),
                "min_cgpa": Decimal(cgpa), "eligible_departments": depts, "eligible_qualifications": quals,
                "deadline": timezone.localdate() + timedelta(days=30), "openings": 2})
            if created:
                for skill_name in skills:
                    skill = Skill.objects.filter(name__iexact=skill_name).first()
                    if skill:
                        JobSkill.objects.get_or_create(job=job, skill=skill)
            jobs[title] = job

        for s_email, title, status in APPLICATIONS:
            application, created = Application.objects.get_or_create(
                student=students[s_email], job=jobs[title], defaults={"status": status})
            if created:
                ApplicationHistory.objects.create(application=application, status="applied", note="Application submitted.")
                if status != "applied":
                    ApplicationHistory.objects.create(application=application, status=status, note="Updated by company.")

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Logins (password {PASSWORD}): admin@careerconnect.demo, "
            "hr@technova.demo, aarav@student.demo"))