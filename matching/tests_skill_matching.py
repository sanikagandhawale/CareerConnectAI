from django.test import TestCase

from .skill_matching import match_skills


class SkillMatchingTests(TestCase):
    def test_example_is_80_percent(self):
        required = ["Python", "Django", "MySQL", "REST API", "JavaScript"]
        owned = ["Python", "Django", "MySQL", "HTML", "CSS", "JavaScript"]
        result = match_skills(required, owned)
        self.assertEqual(result["percent"], 80.0)
        self.assertEqual(result["missing"], ["REST API"])

    def test_aliases_and_case_insensitive(self):
        result = match_skills(["JavaScript", "REST API", "Node.js"], ["js", "RESTful APIs", "nodejs"])
        self.assertEqual(result["percent"], 100.0)

    def test_no_required_skills_is_zero(self):
        self.assertEqual(match_skills([], ["Python"])["percent"], 0.0)

    def test_duplicates_counted_once(self):
        self.assertEqual(match_skills(["Python", "python"], ["Python"])["percent"], 100.0)