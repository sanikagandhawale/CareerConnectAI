import os
import re
from django import forms
from django.conf import settings
from PIL import Image

from urllib.parse import urlsplit

from django.core.exceptions import ValidationError

FORMAT_EXT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MAX_PIXELS = 25_000_000


def validate_profile_image(uploaded):
    max_mb = settings.PROFILE_PICTURE_MAX_SIZE_MB
    ext = os.path.splitext(uploaded.name)[1].lower()
    if ext not in ALLOWED_EXT:
        raise forms.ValidationError("Only JPG, JPEG, PNG and WEBP images are allowed.")
    if uploaded.size == 0:
        raise forms.ValidationError("The uploaded file is empty.")
    if uploaded.size > max_mb * 1024 * 1024:
        raise forms.ValidationError(f"Image is too large. Maximum size is {max_mb} MB.")
    try:
        uploaded.seek(0)
        image = Image.open(uploaded)
        fmt = image.format
        if image.width * image.height > MAX_PIXELS:
            raise forms.ValidationError("Image dimensions are too large.")
        image.verify()                      # checks the file really is a valid image
    except forms.ValidationError:
        raise
    except Exception:
        raise forms.ValidationError("This file is not a valid image.")
    if fmt not in FORMAT_EXT:
        raise forms.ValidationError("Only JPG, JPEG, PNG and WEBP images are allowed.")
    uploaded.seek(0)
    uploaded.name = f"upload{FORMAT_EXT[fmt]}"   # extension always matches the real format
    return uploaded
# ---------- Professional profile links (optional fields) ----------
LINK_RULES = {
    "linkedin": {
        "label": "LinkedIn", "domain": "linkedin.com",
        "path": re.compile(r"^/in/[\w\-%.]{3,100}/?$"),
        "example": "https://www.linkedin.com/in/your-profile",
    },
    "github": {
        "label": "GitHub", "domain": "github.com",
        "path": re.compile(r"^/[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/?$"),
        "example": "https://github.com/your-username",
    },
}


def _check_profile_url(value, kind):
    """Accept only https links on the real domain (or a subdomain) that look like a profile."""
    rule = LINK_RULES[kind]
    url = (value or "").strip()
    invalid = ValidationError(
        f"Enter a valid {rule['label']} profile link, for example {rule['example']}.", code="invalid")
    if len(url) > 200 or re.search(r"[\x00-\x20\x7f]", url):
        raise invalid
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise invalid
    if parts.scheme.lower() != "https":
        raise ValidationError(
            f"Please enter a {rule['label']} link that starts with https:// "
            "(other link types are not allowed).", code="insecure")
    if parts.username or parts.password or port is not None:
        raise invalid
    host = (parts.hostname or "").lower()
    domain = rule["domain"]
    if host != domain and not host.endswith("." + domain):
        raise invalid
    if not rule["path"].match(parts.path):
        raise invalid
    return url


def validate_linkedin_url(value):
    _check_profile_url(value, "linkedin")


def validate_github_url(value):
    _check_profile_url(value, "github")


def clean_profile_link(value, kind):
    """Form helper. Empty -> None (link removed). 'github.com/me' -> 'https://github.com/me'."""
    value = (value or "").strip()
    if not value:
        return None
    if ":" not in value:                      # no scheme typed: assume https
        value = "https://" + value.lstrip("/")
    return _check_profile_url(value, kind)


def safe_profile_link(value, kind):
    """For templates: returns the link only if it is still valid, otherwise ''."""
    if not value:
        return ""
    try:
        return _check_profile_url(value, kind)
    except ValidationError:
        return ""