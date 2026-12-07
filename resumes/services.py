import logging
import re
from decimal import Decimal
from functools import lru_cache

import pdfplumber
import spacy
from django.db import transaction
from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans

from students.models import Skill, StudentSkill

from .models import Resume, ResumeScreeningResult

logger = logging.getLogger(__name__)

MAX_PAGES = 10
MIN_TEXT_CHARS = 100

# Alternative spellings -> canonical skill name (must exist in the Skill database)
ALIASES = {
    "JS": "JavaScript", "ReactJS": "React", "React.js": "React", "NodeJS": "Node.js",
    "Vue": "Vue.js", "VueJS": "Vue.js", "Postgres": "PostgreSQL", "ML": "Machine Learning",
    "OOP": "Object-Oriented Programming", "OOPs": "Object-Oriented Programming",
    "Scikit learn": "Scikit-learn", "sklearn": "Scikit-learn", "Natural Language Processing": "NLP",
    "Google Cloud Platform": "Google Cloud", "GCP": "Google Cloud", "Spring": "Spring Boot",
    "DSA": "Data Structures", "Power-BI": "Power BI", "RESTful API": "REST API", "RESTful APIs": "REST API",
}
# Short or common-word skills must match with exact capitalisation (e.g. "Go", not "go to")
CASE_SENSITIVE = {"c", "go", "r", "excel"}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}\b")
CGPA_RE = re.compile(r"(?:cgpa|gpa)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)", re.I)
SECTION_KEYWORDS = {
    "Education": ["education", "academic"],
    "Experience": ["experience", "internship", "employment"],
    "Projects": ["projects", "project"],
    "Skills": ["skills", "technical skills"],
    "Certifications": ["certifications", "certification", "courses"],
    "Achievements": ["achievements", "awards"],
}


class ResumeProcessingError(Exception):
    """Raised with a user-friendly message when a resume cannot be processed."""


@lru_cache(maxsize=1)
def get_nlp():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        logger.warning("spaCy model en_core_web_sm not found; using blank English tokenizer.")
        return spacy.blank("en")


def extract_text(resume_file):
    """Extract raw text from a PDF file object with pdfplumber."""
    try:
        with pdfplumber.open(resume_file) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages[:MAX_PAGES]]
            page_count = len(pdf.pages)
    except Exception as exc:
        raise ResumeProcessingError("The PDF could not be read. It may be corrupted or password protected.") from exc
    raw = "\n".join(pages).strip()
    if len(raw) < MIN_TEXT_CHARS:
        raise ResumeProcessingError(
            "No readable text was found. The PDF may be a scanned image or nearly empty. "
            "Please upload a text-based PDF."
        )
    return raw, page_count


def clean_text(raw):
    text = raw.replace("\u00a0", " ")
    text = re.sub(r"[•●▪■◦►▶✓✔·|]", " ", text)
    text = re.sub(r"[^\w\s@.+#/&,:;()\-]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def _build_matchers(nlp):
    lower, exact = PhraseMatcher(nlp.vocab, attr="LOWER"), PhraseMatcher(nlp.vocab)
    canonical = {s.name.lower(): s.name for s in Skill.objects.all()}
    patterns = [(name, name) for name in canonical.values()]
    patterns += [(alias, canonical[target.lower()]) for alias, target in ALIASES.items()
                 if target.lower() in canonical]
    for text, skill_name in patterns:
        matcher = exact if text.lower() in CASE_SENSITIVE else lower
        matcher.add(skill_name, [nlp.make_doc(text)])
    return lower, exact


def extract_skills(text):
    """Return {skill_name: mention_count} for skills from the skill database found in text."""
    nlp = get_nlp()
    doc = nlp(re.sub(r"\s+", " ", text)[:100000])
    lower, exact = _build_matchers(nlp)
    hits = {}
    for matcher in (lower, exact):
        for match_id, start, end in matcher(doc):
            hits[(start, end)] = nlp.vocab.strings[match_id]
    found = {}
    for span in filter_spans([doc[s:e] for s, e in hits]):  # longest match wins (e.g. C++ over C)
        name = hits[(span.start, span.end)]
        found[name] = found.get(name, 0) + 1
    return found


def extract_info(raw_text, cleaned_text):
    email = EMAIL_RE.search(raw_text)
    phone = PHONE_RE.search(raw_text)
    cgpa = None
    for match in CGPA_RE.finditer(raw_text):
        value = Decimal(match.group(1))
        if 0 < value <= 10:
            cgpa = value
            break
    sections = [
        label for label, words in SECTION_KEYWORDS.items()
        if any(re.search(rf"^\s*{w}\b", cleaned_text, re.I | re.M) for w in words)
    ]
    return {
        "email": email.group(0) if email else "",
        "phone": re.sub(r"[\s-]", "", phone.group(0)) if phone else "",
        "cgpa": cgpa,
        "sections": ",".join(sections),
    }


def process_resume(resume):
    """Run the full screening pipeline. Returns True on success, False on failure."""
    resume.status = Resume.Status.PROCESSING
    resume.error_message = ""
    resume.save(update_fields=["status", "error_message", "updated_at"])
    try:
        with resume.file.open("rb") as handle:
            raw, page_count = extract_text(handle)
        cleaned = clean_text(raw)
        found = extract_skills(cleaned)
        info = extract_info(raw, cleaned)
    except ResumeProcessingError as exc:
        resume.status = Resume.Status.FAILED
        resume.error_message = str(exc)
        resume.save(update_fields=["status", "error_message", "updated_at"])
        ResumeScreeningResult.objects.filter(resume=resume).delete()
        resume.student.student_skills.filter(source=StudentSkill.Source.RESUME).delete()
        return False

    with transaction.atomic():
        ResumeScreeningResult.objects.update_or_create(
            resume=resume,
            defaults={
                "extracted_text": cleaned,
                "page_count": page_count,
                "word_count": len(cleaned.split()),
                "detected_email": info["email"],
                "detected_phone": info["phone"],
                "detected_cgpa": info["cgpa"],
                "sections_found": info["sections"],
                "skills_found": len(found),
            },
        )
        student = resume.student
        student.student_skills.filter(source=StudentSkill.Source.RESUME).delete()
        for skill in Skill.objects.filter(name__in=found.keys()):
            StudentSkill.objects.get_or_create(
                student=student, skill=skill, defaults={"source": StudentSkill.Source.RESUME})
        resume.status = Resume.Status.COMPLETED
        resume.save(update_fields=["status", "updated_at"])
    return True