from collections import Counter

from django.shortcuts import render

from accounts.decorators import role_required
from accounts.models import User
from accounts.utils import paginate
from jobs.eligibility import open_jobs
from students.views import get_student

from .learning import get_suggestion
from .services import compute_match, recommend_jobs, student_skill_map


@role_required(User.Role.STUDENT)
def recommendations(request):
    student = get_student(request.user)
    recs, hidden = recommend_jobs(student)
    page, querystring = paginate(request, recs, per_page=6)
    context = {
        "page": page, "querystring": querystring, "hidden": hidden,
        "total": len(recs), "has_skills": bool(student_skill_map(student)),
    }
    return render(request, "matching/recommendations.html", context)


@role_required(User.Role.STUDENT)
def skill_gap(request):
    student = get_student(request.user)
    skill_map = student_skill_map(student)
    jobs = list(open_jobs())
    matches = {job.pk: compute_match(skill_map, job) for job in jobs}

    selected = None
    job_id = request.GET.get("job", "")
    if job_id.isdigit():
        selected = next((j for j in jobs if j.pk == int(job_id)), None)
    if selected is None and jobs:
        selected = max(jobs, key=lambda j: matches[j.pk]["percent"])  # default: closest job

    analysis, tips = None, []
    if selected:
        analysis = matches[selected.pk]
        tips = [{"skill": name, "tip": get_suggestion(name)} for name in analysis["missing"]]

    demand = Counter(name for m in matches.values() for name in m["missing"])
    in_demand = [{"skill": name, "jobs": count, "tip": get_suggestion(name)} for name, count in demand.most_common(5)]

    context = {
        "jobs": jobs, "selected": selected, "analysis": analysis, "tips": tips,
        "in_demand": in_demand, "has_skills": bool(skill_map),
    }
    return render(request, "matching/skill_gap.html", context)