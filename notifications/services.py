from django.conf import settings
from django.core.mail import send_mail

from .models import Notification


def _email(user, title, message):
    if user.email:
        send_mail(
            title, f"Hello {user.name or 'there'},\n\n{message}\n\nCareerConnect AI",
            settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True,
        )


def notify(user, title, message, link="", kind="info", send_email=True):
    """Store an in-app notification and (optionally) email the user."""
    notification = Notification.objects.create(user=user, title=title, message=message, link=link, kind=kind)
    if send_email:
        _email(user, title, message)
    return notification


def notify_many(users, title, message, link="", kind="info", send_email=True):
    users = list(users)
    Notification.objects.bulk_create(
        [Notification(user=u, title=title, message=message, link=link, kind=kind) for u in users])
    if send_email:
        for user in users:
            _email(user, title, message)
    return len(users)