from django.core.management.base import BaseCommand

from students.models import Skill

TECHNICAL = [
    "Python", "Java", "C", "C++", "C#", "JavaScript", "TypeScript", "PHP", "Ruby", "Go", "Kotlin", "Swift",
    "HTML", "CSS", "Bootstrap", "React", "Angular", "Vue.js", "Node.js", "Express.js", "jQuery",
    "Django", "Flask", "FastAPI", "Spring Boot", "Laravel", ".NET",
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Oracle", "Redis",
    "Git", "GitHub", "Docker", "Kubernetes", "Linux", "AWS", "Azure", "Google Cloud", "CI/CD", "REST API",
    "Machine Learning", "Deep Learning", "Data Science", "Data Analysis", "NLP", "Computer Vision",
    "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy", "Matplotlib", "Power BI", "Tableau", "Excel",
    "Data Structures", "Algorithms", "Object-Oriented Programming", "Software Testing", "Selenium",
    "Cyber Security", "Networking", "Android Development", "Flutter", "UI/UX Design", "Figma",
]
SOFT = [
    "Communication", "Teamwork", "Leadership", "Problem Solving", "Time Management",
    "Critical Thinking", "Adaptability", "Creativity", "Presentation", "Collaboration",
]


class Command(BaseCommand):
    help = "Seed the predefined skill database"

    def handle(self, *args, **options):
        created = 0
        for names, category in ((TECHNICAL, Skill.Category.TECHNICAL), (SOFT, Skill.Category.SOFT)):
            for name in names:
                _, was_created = Skill.objects.get_or_create(name=name, defaults={"category": category})
                created += was_created
        self.stdout.write(self.style.SUCCESS(f"Skill database ready. {created} new skills added."))