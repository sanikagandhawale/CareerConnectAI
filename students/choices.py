from datetime import date

DEPARTMENT_CHOICES = [
    ("Computer Science", "Computer Science"),
    ("Information Technology", "Information Technology (IT)"),
    ("Computer Applications", "Computer Applications"),
    ("Electronics and Communication", "Electronics and Communication"),
    ("Electrical Engineering", "Electrical Engineering"),
    ("Mechanical Engineering", "Mechanical Engineering"),
    ("Civil Engineering", "Civil Engineering"),
    ("Human Resources", "Human Resources"),
    ("Finance", "Finance"),
    ("Marketing", "Marketing"),
    ("Business Management", "Business Management"),
    ("Operations Management", "Operations Management"),
    ("Back Office Operations", "Back Office Operations"),
    ("Administration", "Administration"),
    ("Other", "Other"),
]

DEGREE_CHOICES = [(d, d) for d in (
    "B.Tech", "B.E.", "BCA", "B.Sc.", "BBA", "B.Com", "B.A.",
    "M.Tech", "M.E.", "MCA", "M.Sc.", "MBA", "M.Com", "M.A.", "Diploma", "Other")]

YEARS_BACK = 15
YEARS_AHEAD = 8


def year_choices(current=None):
    """Graduation years, newest first. A saved year outside the range is kept."""
    this_year = date.today().year
    years = set(range(max(2000, this_year - YEARS_BACK), this_year + YEARS_AHEAD + 1))
    if current:
        years.add(int(current))
    return [("", "Select year")] + [(str(y), str(y)) for y in sorted(years, reverse=True)]


def choices_with_current(choices, current, blank_label):
    """Return (options, selected). Keeps old free-text values instead of losing them."""
    blank = [("", blank_label)]
    cleaned = " ".join(str(current or "").split())
    if not cleaned:
        return blank + list(choices), ""
    for value, label in choices:
        if cleaned.lower() in (value.lower(), label.lower()):
            return blank + list(choices), value
    return blank + [(cleaned, f"{cleaned} (current)")] + list(choices), cleaned