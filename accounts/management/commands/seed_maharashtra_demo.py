from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from jobs.models import Job, JobSkill
from students.models import Skill, Student, StudentSkill

PASSWORD = "Demo@12345"   # used only for accounts created by this command

SOFT = {"Communication", "Teamwork", "Leadership", "Problem Solving", "Time Management",
        "Presentation", "Management", "Collaboration"}

# key: (name, email, industry, city, size, description)
COMPANIES = {
    "mts": ("Maharashtra Tech Solutions", "hr@maharashtratech.demo", "IT Services", "Pune", "51-500",
            "Pune-based IT services company building web and enterprise applications for regional clients."),
    "tns": ("TechNova Systems", "hr@technovasystems.demo", "Software Development", "Mumbai", "501-5000",
            "Product engineering company working on fintech and logistics software."),
    "iso": ("Infosphere Technologies", "hr@infospheretech.demo", "IT Services", "Nagpur", "51-500",
            "Nagpur software firm offering backend, database and support services."),
    "ngs": ("NextGen Software Solutions", "hr@nextgensoft.demo", "Software Development", "Nashik", "51-500",
            "Custom software house focused on Java and Python solutions for manufacturing clients."),
    "dct": ("DigitalCore Technologies", "hr@digitalcore.demo", "Data & Digital Services", "Navi Mumbai", "51-500",
            "Analytics and digital marketing technology company."),
    "bpc": ("BrightPath Consulting", "hr@brightpath.demo", "Management Consulting", "Thane", "51-500",
            "Business and HR consulting firm helping companies improve operations."),
    "swi": ("SmartWave IT Services", "hr@smartwave.demo", "IT Services", "Chhatrapati Sambhajinagar", "1-50",
            "Growing IT services startup delivering web and Java applications."),
    "pbs": ("PrimeServe Business Solutions", "hr@primeserve.demo", "BPO & Back Office", "Kolhapur", "501-5000",
            "Business process outsourcing company handling accounts, data and customer support."),
    "vgs": ("Vertex Global Services", "hr@vertexglobal.demo", "BPO & Back Office", "Pune", "501-5000",
            "Global business services provider for MIS, finance and non-voice processes."),
    "ixt": ("InnovateX Technologies", "hr@innovatex.demo", "Software Development", "Mumbai", "51-500",
            "Software and analytics company building products for retail and finance."),
}

NEW_COMPANY_EMAILS = {
    "mts": "hr@maharashtratech.in", "tns": "hr@technovasystems.in", "iso": "hr@infospheretech.in",
    "ngs": "hr@nextgensoft.in", "dct": "hr@digitalcore.in", "bpc": "hr@brightpath.in",
    "swi": "hr@smartwave.in", "pbs": "hr@primeserve.in", "vgs": "hr@vertexglobal.in",
    "ixt": "hr@innovatex.in",
}
LEGACY_EMAILS = {}   # new email (lowercase) -> old .demo email, used to rename existing accounts
for _key, _new in NEW_COMPANY_EMAILS.items():
    _name, _old, *_rest = COMPANIES[_key]
    LEGACY_EMAILS[_new.lower()] = _old
    COMPANIES[_key] = (_name, _new, *_rest)


def student_email(name):
    first, last = name.lower().split()
    return f"{first}.{last}2026@gmail.com"


def legacy_student_email(name):
    first, last = name.lower().split()
    return f"{first}.{last}@student.demo"

IT_D = "Computer Science, Information Technology, Computer Applications"
IT_Q = "B.Tech, B.E., BCA, MCA, B.Sc., M.Sc."
SUP_D = IT_D + ", Electronics and Communication"
MK_D, MK_Q = "Marketing, Business Management", "BBA, MBA, B.Com, B.A."
FIN_D, FIN_Q = "Finance, Business Management", "B.Com, BBA, MBA, M.Com"
FT, PT, IN = "full_time", "part_time", "internship"

# company, title, location, type, salary lo, hi (LPA), min CGPA, departments, qualifications,
# openings, experience, skills, description
JOBS = [
    ("mts", "Python Developer", "Pune", FT, 4.5, 7.0, 6.5, IT_D, IT_Q, 3, "Freshers",
     ["Python", "Django", "MySQL", "Git"], "Build and maintain Python services for client projects."),
    ("mts", "Django Developer", "Remote", FT, 6.5, 9.0, 7.0, IT_D, IT_Q, 2, "1-2 years",
     ["Python", "Django", "REST API", "MySQL", "HTML"], "Develop Django REST APIs and admin tools."),
    ("mts", "QA Tester", "Pune", FT, 3.5, 5.5, 6.0, SUP_D, IT_Q, 2, "Freshers",
     ["Software Testing", "Selenium", "SQL", "Communication"], "Write test cases and run manual and automated tests."),
    ("mts", "Software Engineering Intern", "Pune", IN, 1.8, 2.4, 6.0, IT_D, IT_Q, 4, "Freshers",
     ["Python", "Java", "Data Structures", "Problem Solving"], "Six-month internship with mentoring on live projects."),

    ("tns", "Full Stack Developer", "Mumbai", FT, 6.5, 9.5, 7.0, IT_D, IT_Q, 2, "1 year",
     ["JavaScript", "React", "Node.js", "MySQL", "REST API"], "Build features across React front end and Node.js back end."),
    ("tns", "Frontend Developer", "Mumbai", FT, 4.5, 6.5, 6.5, IT_D, IT_Q, 2, "Freshers",
     ["HTML", "CSS", "JavaScript", "React"], "Create responsive interfaces for web products."),
    ("tns", "Java Developer", "Navi Mumbai", FT, 5.0, 8.0, 6.5, IT_D, IT_Q, 3, "Freshers",
     ["Java", "Spring Boot", "MySQL", "REST API"], "Develop microservices with Spring Boot."),
    ("tns", "Web Developer", "Remote", PT, 2.4, 3.6, 6.0, "", "", 2, "Freshers",
     ["HTML", "CSS", "JavaScript"], "Part-time role maintaining marketing websites."),

    ("iso", "Backend Developer", "Nagpur", FT, 4.5, 7.5, 6.5, IT_D, IT_Q, 2, "Freshers",
     ["Python", "Django", "SQL", "REST API"], "Build backend modules and APIs."),
    ("iso", "SQL Developer", "Nagpur", FT, 4.0, 6.0, 6.5, IT_D, IT_Q, 2, "Freshers",
     ["SQL", "MySQL", "Excel", "Problem Solving"], "Write queries, reports and stored procedures."),
    ("iso", "Technical Support Engineer", "Nagpur", FT, 3.0, 4.2, 6.0, "", "", 4, "Freshers",
     ["Communication", "Linux", "Problem Solving", "SQL"], "Provide first and second level technical support."),
    ("iso", "Data Analyst Intern", "Nagpur", IN, 1.5, 2.1, 6.5, "", "", 3, "Freshers",
     ["Python", "SQL", "Excel", "Data Analysis"], "Support the analytics team with reports and dashboards."),

    ("ngs", "Software Engineer", "Nashik", FT, 5.5, 8.5, 7.0, IT_D, IT_Q, 2, "Freshers",
     ["Java", "Data Structures", "SQL", "Git"], "Design and develop Java applications."),
    ("ngs", "Python Developer Intern", "Nashik", IN, 1.2, 1.8, 6.0, IT_D, IT_Q, 3, "Freshers",
     ["Python", "Git", "Problem Solving"], "Internship on automation and scripting projects."),
    ("ngs", "Web Developer", "Nashik", FT, 3.6, 6.0, 6.0, IT_D, IT_Q, 2, "Freshers",
     ["HTML", "CSS", "JavaScript", "Git"], "Develop and maintain client websites."),
    ("ngs", "Technical Support Engineer", "Nashik", PT, 2.0, 2.8, 6.0, SUP_D, "", 2, "Freshers",
     ["Communication", "Problem Solving", "Linux"], "Part-time evening support role."),

    ("dct", "Junior Data Scientist", "Navi Mumbai", FT, 6.5, 10.0, 7.5, IT_D, "B.Tech, B.E., MCA, M.Sc.", 2, "Freshers",
     ["Python", "Pandas", "Machine Learning", "SQL"], "Build and evaluate machine learning models."),
    ("dct", "Data Analyst", "Navi Mumbai", FT, 4.5, 7.0, 7.0, "", "", 3, "Freshers",
     ["Python", "SQL", "Power BI", "Excel", "Data Analysis"], "Analyse data and build Power BI dashboards."),
    ("dct", "Digital Marketing Associate", "Navi Mumbai", FT, 3.0, 4.8, 6.0, MK_D, MK_Q, 3, "Freshers",
     ["Digital Marketing", "Marketing", "Communication", "Excel"], "Run campaigns and report on performance."),
    ("dct", "Frontend Developer", "Remote", FT, 4.5, 7.5, 6.5, IT_D, IT_Q, 2, "Freshers",
     ["HTML", "CSS", "JavaScript", "React"], "Remote-first front end role."),

    ("bpc", "Business Analyst", "Thane", FT, 5.0, 8.0, 7.0, IT_D + ", Business Management, Finance",
     "MBA, BBA, B.Tech, B.E., BCA, MCA", 2, "Freshers",
     ["Business Analysis", "SQL", "Excel", "Communication", "Presentation"], "Gather requirements and analyse business processes."),
    ("bpc", "Project Coordinator", "Thane", FT, 3.5, 5.5, 6.5, "", "", 2, "1 year",
     ["Management", "Communication", "Teamwork", "Time Management", "Excel"], "Coordinate project tasks, timelines and reporting."),
    ("bpc", "HR Executive", "Thane", FT, 3.0, 4.5, 6.0, "Business Management, Human Resources", MK_Q, 2, "Freshers",
     ["Recruitment", "Communication", "Excel", "Teamwork"], "Handle recruitment coordination and employee records."),
    ("bpc", "Business Development Executive", "Mumbai", FT, 3.5, 5.5, 6.0, "", "", 3, "Freshers",
     ["Marketing", "Communication", "Presentation", "Teamwork"], "Generate leads and support client proposals."),

    ("swi", "Java Developer", "Chhatrapati Sambhajinagar", FT, 4.5, 7.0, 6.5, IT_D, IT_Q, 2, "Freshers",
     ["Java", "Spring Boot", "MySQL", "Git"], "Develop and test Java web applications."),
    ("swi", "Full Stack Developer", "Chhatrapati Sambhajinagar", FT, 6.5, 9.0, 7.0, IT_D, IT_Q, 1, "2 years",
     ["Python", "Django", "JavaScript", "React", "MySQL"], "Own features end to end."),
    ("swi", "QA Tester", "Remote", PT, 2.4, 3.6, 6.0, SUP_D, "", 2, "Freshers",
     ["Software Testing", "Selenium", "Communication"], "Part-time remote testing role."),
    ("swi", "Web Development Intern", "Chhatrapati Sambhajinagar", IN, 1.0, 1.5, 6.0, "", "", 4, "Freshers",
     ["HTML", "CSS", "JavaScript"], "Learn by building real web pages."),

    ("pbs", "Back Office Executive", "Kolhapur", FT, 2.4, 3.6, 6.0, "", "", 5, "Freshers",
     ["MS Office", "Excel", "Data Entry", "Communication"], "Manage records, documents and back-office tasks."),
    ("pbs", "Data Entry Operator", "Kolhapur", PT, 1.5, 2.4, 6.0, "", "", 5, "Freshers",
     ["Data Entry", "MS Office", "Time Management"], "Part-time data entry with accuracy targets."),
    ("pbs", "Customer Support Executive", "Kolhapur", FT, 2.4, 3.8, 6.0, "", "", 6, "Freshers",
     ["Customer Support", "Communication", "MS Office", "Problem Solving"], "Handle customer queries by email and chat."),
    ("pbs", "Accounts Executive", "Kolhapur", FT, 3.0, 4.5, 6.0, FIN_D, FIN_Q, 2, "Freshers",
     ["Accounting", "Tally", "Excel", "MS Office"], "Maintain ledgers, invoices and reconciliations."),

    ("vgs", "Process Associate", "Pune", FT, 2.6, 3.8, 6.0, "", "", 8, "Freshers",
     ["Communication", "MS Office", "Teamwork", "Customer Support"], "Process client transactions to quality targets."),
    ("vgs", "MIS Executive", "Pune", FT, 3.5, 5.0, 6.5, "", "", 2, "1 year",
     ["Excel", "SQL", "MS Office", "Data Analysis"], "Prepare daily and weekly MIS reports."),
    ("vgs", "Non-Voice Process Associate", "Pune", FT, 2.2, 3.2, 6.0, "", "", 8, "Freshers",
     ["Data Entry", "MS Office", "Communication"], "Email and chat based process support."),
    ("vgs", "Finance Assistant", "Pune", FT, 3.0, 4.2, 6.5, FIN_D, FIN_Q, 2, "Freshers",
     ["Accounting", "Excel", "Tally", "MS Office"], "Support payables, receivables and month-end close."),

    ("ixt", "Software Engineer", "Mumbai", FT, 7.0, 11.0, 7.5, IT_D, IT_Q, 2, "2 years",
     ["Java", "Python", "Data Structures", "SQL", "Git"], "Build scalable services for retail and finance clients."),
    ("ixt", "Marketing Executive", "Mumbai", FT, 3.5, 5.5, 6.0, MK_D, MK_Q, 2, "Freshers",
     ["Marketing", "Digital Marketing", "Communication", "Presentation"], "Plan campaigns and manage social channels."),
    ("ixt", "Operations Executive", "Mumbai", FT, 3.5, 5.0, 6.0, "", "", 3, "Freshers",
     ["Management", "Excel", "Communication", "Problem Solving"], "Coordinate day-to-day operations and vendors."),
    ("ixt", "Data Analyst Intern", "Remote", IN, 1.5, 2.4, 6.5, "", "", 3, "Freshers",
     ["Python", "Excel", "Power BI", "Data Analysis"], "Remote internship on business dashboards."),
]

# name, department, degree, grad year, CGPA, experience, interests, college, skills
STUDENTS = [
    ("Aarav Deshmukh", "Computer Science", "B.Tech", 2026, "8.40", 0, "Backend Developer, Python Developer",
     "Sahyadri Institute of Technology", ["Python", "Django", "MySQL", "HTML", "CSS", "Git", "REST API"]),
    ("Sneha Patil", "Information Technology", "B.E.", 2026, "8.90", 0, "Data Analyst, Data Scientist",
     "Godavari College of Engineering", ["Python", "SQL", "Pandas", "Data Analysis", "Power BI", "Excel", "Communication"]),
    ("Omkar Kulkarni", "Computer Science", "B.Tech", 2027, "7.60", 1, "Full Stack Developer",
     "Sahyadri Institute of Technology", ["JavaScript", "React", "Node.js", "HTML", "CSS", "MySQL", "Git"]),
    ("Pooja Joshi", "Computer Applications", "BCA", 2026, "7.80", 0, "Web Developer, Frontend Developer",
     "Vidarbha College of Computer Applications", ["HTML", "CSS", "JavaScript", "React", "Communication"]),
    ("Aditya Shinde", "Information Technology", "B.E.", 2027, "7.20", 0, "Java Developer, Software Engineer",
     "Godavari College of Engineering", ["Java", "Spring Boot", "MySQL", "Data Structures", "Git"]),
    ("Priya Jadhav", "Business Management", "MBA", 2026, "8.10", 1, "HR Executive, Operations Executive",
     "Krishna Institute of Management", ["Management", "Communication", "Teamwork", "Excel", "Recruitment", "Time Management"]),
    ("Rohan Pawar", "Electronics and Communication", "B.E.", 2027, "6.50", 0, "Technical Support, QA Tester",
     "Konkan Institute of Technology", ["Linux", "Problem Solving", "Software Testing", "Communication", "SQL", "Selenium"]),
    ("Sakshi More", "Marketing", "BBA", 2026, "7.40", 0, "Digital Marketing, Marketing Executive",
     "Krishna Institute of Management", ["Marketing", "Digital Marketing", "Communication", "Presentation", "Excel"]),
    ("Saurabh Chavan", "Finance", "B.Com", 2026, "6.90", 0, "Accounts Executive, Finance Assistant",
     "Konkan College of Commerce", ["Accounting", "Tally", "Excel", "MS Office", "Communication"]),
    ("Ananya Deshpande", "Computer Science", "M.Sc.", 2027, "9.20", 0, "Junior Data Scientist, Machine Learning",
     "Sahyadri Institute of Technology", ["Python", "Machine Learning", "Pandas", "SQL", "Data Analysis", "NumPy"]),
    ("Atharva Gaikwad", "Back Office Operations", "B.Com", 2026, "6.20", 0, "Back Office Executive, Data Entry",
     "Konkan College of Commerce", ["Data Entry", "MS Office", "Excel", "Time Management", "Communication"]),
    ("Rutuja Kadam", "Computer Applications", "MCA", 2027, "8.00", 2, "Django Developer, Full Stack Developer",
     "Vidarbha College of Computer Applications", ["Python", "Django", "JavaScript", "MySQL", "REST API", "Git", "React"]),
    ("Siddharth Bhosale", "Business Management", "MBA", 2028, "7.70", 1, "Business Analyst, Project Coordinator",
     "Krishna Institute of Management", ["Business Analysis", "Excel", "SQL", "Presentation", "Communication", "Leadership"]),
    ("Neha Wagh", "Back Office Operations", "BBA", 2027, "6.80", 0, "Customer Support, Process Associate",
     "Konkan College of Commerce", ["Customer Support", "Communication", "MS Office", "Teamwork", "Problem Solving"]),
    ("Tanvi Apte", "Information Technology", "B.Sc.", 2028, "7.90", 0, "QA Tester, Web Developer",
     "Godavari College of Engineering", ["HTML", "CSS", "JavaScript", "Software Testing", "Selenium", "Communication"]),
]

CODING = {"Python", "Java", "JavaScript", "HTML"}


def only_fields(model, data):
    """Keep only keys that really are fields of the model (never invent fields)."""
    names = {f.name for f in model._meta.get_fields()}
    return {k: v for k, v in data.items() if k in names}


def ensure_skill(name):
    skill = Skill.objects.filter(name__iexact=name).first()
    if skill is None:
        skill = Skill.objects.create(
            name=name, category=Skill.Category.SOFT if name in SOFT else Skill.Category.TECHNICAL)
    return skill


class Command(BaseCommand):
    help = "Add demo companies, Maharashtrian students and job listings (safe to run many times)."

    def handle(self, *args, **options):
        if "part_time" not in dict(Job.JobType.choices):
            raise CommandError("Job.JobType has no Part-time yet. Run: python manage.py migrate")
        call_command("seed_skills", verbosity=0)
        stats = dict(companies=0, students=0, jobs=0, skipped=0)

        with transaction.atomic():
            companies = self.seed_companies(stats)
            students = self.seed_students(stats)
            self.seed_jobs(companies, stats)

        self.stdout.write(self.style.SUCCESS(
            f"Created: {stats['companies']} companies, {stats['students']} students, {stats['jobs']} jobs. "
            f"Already existing or skipped: {stats['skipped']}."))
        self.report(students)

    # ---------- helpers ----------
    def make_user(self, email, name, phone, role, stats):
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            old = LEGACY_EMAILS.get(email.lower())
            old_user = User.objects.filter(email__iexact=old).first() if old else None
            if old_user and old_user.role == role:       # rename an account made by the earlier seed
                old_user.email = email
                old_user.username = email
                old_user.save(update_fields=["email", "username", "updated_at"])
                self.stdout.write(f"Renamed {old} -> {email}")
                stats["skipped"] += 1
                return old_user, False
        if user:
            if user.role != role:
                self.stdout.write(self.style.WARNING(f"{email} exists with another role. Skipped."))
            stats["skipped"] += 1
            return (user if user.role == role else None), False
        user = User.objects.create_user(
            email, email, PASSWORD, name=name, phone=phone, role=role, is_approved=True)
        return user, True

    def seed_companies(self, stats):
        result = {}
        for n, (key, (name, email, industry, city, size, desc)) in enumerate(COMPANIES.items(), 1):
            user, created = self.make_user(email, name, f"98200{n:05d}", User.Role.COMPANY, stats)
            if user is None:
                continue
            if created:
                stats["companies"] += 1
            company, _ = Company.objects.get_or_create(user=user, defaults=only_fields(Company, {
                "industry": industry, "location": city, "size": size, "description": desc,
                "website": f"https://{email.split('@')[1].split('.')[0]}.example.com"}))
            result[key] = company
        return result

    def seed_students(self, stats):
        made = []
        for i, (name, dept, degree, year, cgpa, exp, interests, college, skills) in enumerate(STUDENTS):
            first, last = name.lower().split()
            email = student_email(name)
            LEGACY_EMAILS[email.lower()] = legacy_student_email(name)
            user, created = self.make_user(email, name, f"98765{i + 1:05d}", User.Role.STUDENT, stats)
            if user is None:
                continue
            if created:
                stats["students"] += 1
            slug = f"{first}-{last}-demo"
            student, _ = Student.objects.get_or_create(user=user, defaults=only_fields(Student, {
                "college": college, "department": dept, "degree": degree, "graduation_year": year,
                "cgpa": Decimal(cgpa), "experience_years": exp, "career_interests": interests,
                "linkedin_url": f"https://www.linkedin.com/in/{slug}" if i % 2 == 0 else None,
                "github_url": f"https://github.com/{slug}" if CODING & set(skills) and i % 3 != 2 else None}))
            for skill_name in skills:
                StudentSkill.objects.get_or_create(student=student, skill=ensure_skill(skill_name))
            made.append(student)
        return made

    def seed_jobs(self, companies, stats):
        today = timezone.localdate()
        for n, row in enumerate(JOBS):
            key, title, city, jtype, lo, hi, cgpa, depts, quals, openings, exp, skills, desc = row
            company = companies.get(key)
            if company is None:
                continue
            description = (f"{desc}\n\nExperience required: {exp}.\n"
                           f"Salary range: Rs. {lo:g} - {hi:g} LPA.")
            job, created = Job.objects.get_or_create(company=company, title=title, defaults=only_fields(Job, {
                "description": description, "location": city, "job_type": jtype,
                "package_lpa": Decimal(str(round((lo + hi) / 2, 2))), "openings": openings,
                "min_cgpa": Decimal(str(cgpa)), "eligible_departments": depts,
                "eligible_qualifications": quals,
                "deadline": today + timedelta(days=30 + (n * 5) % 45), "is_active": True}))
            if created:
                stats["jobs"] += 1
                for skill_name in skills:
                    JobSkill.objects.get_or_create(job=job, skill=ensure_skill(skill_name))
            else:
                stats["skipped"] += 1

    def report(self, students):
        self.stdout.write("\nCredentials (common password for accounts created by this command): " + PASSWORD)
        self.stdout.write("Companies: " + ", ".join(v[1] for v in COMPANIES.values()))
        self.stdout.write("Students:  firstname.lastname2026@gmail.com  (e.g. aarav.deshmukh2026@gmail.com)")
        try:
            from matching.services import recommend_jobs
            self.stdout.write("\nEligible jobs per student (existing matching + 50% rule):")
            for student in students:
                recs, hidden = recommend_jobs(student)
                best = f"{recs[0]['percent']}%" if recs else "-"
                self.stdout.write(f"  {student.user.name:<20} eligible: {len(recs):>2}   not eligible: {hidden:>2}   best match: {best}")
        except Exception as exc:   # report only; never break seeding
            self.stdout.write(self.style.WARNING(f"Matching report skipped: {exc}"))