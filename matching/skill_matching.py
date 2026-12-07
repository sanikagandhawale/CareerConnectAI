"""Reusable skill matching. Used by the job recommendation system and the LinkedIn Jobs page.

Skill Match % = matched required skills / total required skills x 100
"""

ALIASES = {
    "js": "javascript", "node": "node.js", "nodejs": "node.js", "reactjs": "react", "react.js": "react",
    "vue": "vue.js", "vuejs": "vue.js", "postgres": "postgresql", "ml": "machine learning",
    "oop": "object-oriented programming", "oops": "object-oriented programming",
    "sklearn": "scikit-learn", "scikit learn": "scikit-learn", "natural language processing": "nlp",
    "gcp": "google cloud", "google cloud platform": "google cloud", "dsa": "data structures",
    "restful api": "rest api", "restful apis": "rest api", "rest apis": "rest api",
}


def normalize_skill(name):
    key = " ".join(str(name).lower().split())
    return ALIASES.get(key, key)


def parse_skill_list(text):
    """'Python, django ,Python' -> ['Python', 'django'] (deduplicated, 60 chars max each)."""
    names, seen = [], set()
    for part in str(text).split(","):
        name = " ".join(part.split())[:60]
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def match_skills(required, owned):
    """Compare required skill names with the skills a student owns.

    Returns {"required", "matched", "missing", "percent"}. Names keep the job's own spelling.
    """
    owned_norm = {normalize_skill(s) for s in owned}
    matched, missing, seen = [], [], set()
    for name in required:
        key = normalize_skill(name)
        if not key or key in seen:
            continue
        seen.add(key)
        (matched if key in owned_norm else missing).append(name)
    total = len(matched) + len(missing)
    percent = round(len(matched) / total * 100, 1) if total else 0.0
    return {"required": matched + missing, "matched": matched, "missing": missing, "percent": percent}