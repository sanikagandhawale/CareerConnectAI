from django.test import TestCase

from students.models import Skill

from .services import clean_text, extract_info, extract_skills


class ResumeServiceTests(TestCase):
    def setUp(self):
        for name in ["Python", "Java", "JavaScript", "C++", "Django", "MySQL", "Machine Learning", "Communication"]:
            Skill.objects.create(name=name)

    def test_extracts_known_skills(self):
        text = "Skills: Python, Django and MySQL. Built a Machine Learning project. Strong communication."
        found = extract_skills(text)
        for name in ["Python", "Django", "MySQL", "Machine Learning", "Communication"]:
            self.assertIn(name, found)

    def test_java_is_not_javascript(self):
        found = extract_skills("Experienced in JavaScript only.")
        self.assertIn("JavaScript", found)
        self.assertNotIn("Java", found)

    def test_unknown_words_ignored(self):
        self.assertEqual(extract_skills("I like cooking and travelling."), {})

    def test_extract_info(self):
        raw = "Education\nCGPA: 8.4\nContact: a.b@college.edu 9876543210\nSkills\nPython"
        info = extract_info(raw, clean_text(raw))
        self.assertEqual(str(info["cgpa"]), "8.4")
        self.assertEqual(info["email"], "a.b@college.edu")
        self.assertEqual(info["phone"], "9876543210")
        self.assertIn("Education", info["sections"])