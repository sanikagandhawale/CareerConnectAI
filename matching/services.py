import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .skill_matching import match_skills
from jobs.eligibility import check_eligibility, open_jobs
from students.models import Skill, StudentSkill


# ---------- Skill matching (transparent formula) ----------

def student_skill_map(student):
    """{lowercase name: display name} of every skill the student has (manual + resume)."""
    names = Skill.objects.filter(student_links__student=student).values_list("name", flat=True)
    return {name.lower(): name for name in names}


def split_skills(required, owned_lower):
    result = match_skills(required, owned_lower)
    return result["matched"], result["missing"], result["percent"]


def compute_match(skill_map, job):
    required = [js.skill.name for js in job.job_skills.all()]
    matched, missing, percent = split_skills(required, set(skill_map))
    return {"required": required, "matched": matched, "missing": missing, "percent": percent}


# ---------- scikit-learn text similarity (tie-breaker only) ----------

def _resume_text(student):
    resume = getattr(student, "resume", None)
    result = getattr(resume, "result", None) if resume else None
    return result.extracted_text if result else ""


def _student_document(student, skill_names):
    return " ".join(list(skill_names) + [_resume_text(student)])


def _job_document(job, required):
    return " ".join([job.title, job.description] + list(required))


def text_similarities(query_doc, docs):
    """Cosine similarity of query_doc against each document (TF-IDF). Returns a list of floats."""
    if not docs or not query_doc.strip():
        return [0.0] * len(docs)
    try:
        matrix = TfidfVectorizer(stop_words="english").fit_transform([query_doc] + list(docs))
    except ValueError:  # empty vocabulary
        return [0.0] * len(docs)
    return [round(float(x), 3) for x in cosine_similarity(matrix[0:1], matrix[1:])[0]]


# ---------- Job recommendations for a student ----------

def recommend_jobs(student):
    """Return (recommendations, hidden_count). Only ELIGIBLE jobs are recommended."""
    skill_map = student_skill_map(student)
    applied = set(student.applications.values_list("job_id", flat=True))
    all_jobs = list(open_jobs())
    owned = set(skill_map)
    eligible_jobs = [job for job in all_jobs if check_eligibility(student, job, owned=owned)[0]]
    hidden = len(all_jobs) - len(eligible_jobs)
    if not eligible_jobs:
        return [], hidden

    matches = [compute_match(skill_map, job) for job in eligible_jobs]
    sims = text_similarities(
        _student_document(student, skill_map.values()),
        [_job_document(job, m["required"]) for job, m in zip(eligible_jobs, matches)],
    )
    rows = [
        {
            "job": job, "percent": m["percent"], "matched": m["matched"], "missing": m["missing"],
            "required": m["required"], "similarity": sim, "applied": job.pk in applied,
        }
        for job, m, sim in zip(eligible_jobs, matches, sims)
    ]
    frame = pd.DataFrame(rows).sort_values(by=["percent", "similarity"], ascending=[False, False], kind="stable")
    return frame.to_dict("records"), hidden


# ---------- Candidate ranking for a job ----------

SORTERS = {
    "match": lambda r: (-r["percent"], -r["similarity"], -r["cgpa_value"]),
    "cgpa": lambda r: (-r["cgpa_value"], -r["percent"]),
    "date": lambda r: -r["applied_ts"],
}


def rank_applicants(job, sort="match"):
    """Rank applicants of a job. Assists the recruiter; never decides hiring."""
    required = [js.skill.name for js in job.job_skills.all()]
    applications = list(job.applications.select_related("student__user"))
    if not applications:
        return []

    skills_by_student = {}
    links = StudentSkill.objects.filter(student__in=[a.student for a in applications]).select_related("skill")
    for link in links:
        skills_by_student.setdefault(link.student_id, []).append(link.skill.name)

    names_per_app = [skills_by_student.get(a.student_id, []) for a in applications]
    sims = text_similarities(
        _job_document(job, required),
        [_student_document(a.student, names) for a, names in zip(applications, names_per_app)],
    )

    rows = []
    for app, names, sim in zip(applications, names_per_app, sims):
        matched, missing, percent = split_skills(required, {n.lower() for n in names})
        eligible, reasons = check_eligibility(app.student, job, check_open=False)
        cgpa = app.student.cgpa
        rows.append({
            "application": app, "student": app.student, "skills": sorted(names),
            "matched": matched, "missing": missing, "percent": percent, "similarity": sim,
            "eligible": eligible, "reasons": reasons,
            "cgpa_value": float(cgpa) if cgpa is not None else -1.0,
            "applied_ts": app.applied_at.timestamp(),
        })
    rows.sort(key=SORTERS.get(sort, SORTERS["match"]))
    for position, row in enumerate(rows, start=1):
        row["rank"] = position
    return rows

