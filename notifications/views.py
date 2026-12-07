from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.utils import paginate

from .models import Notification


@login_required
def list_view(request):
    only_unread = request.GET.get("filter") == "unread"
    items = request.user.notifications.all()
    if only_unread:
        items = items.filter(is_read=False)
    page, querystring = paginate(request, items, per_page=15)
    return render(request, "notifications/list.html",
                  {"page": page, "querystring": querystring, "only_unread": only_unread})


@login_required
def open_notification(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    return redirect(notification.link or "notifications:list")


@login_required
@require_POST
def mark_all_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect("notifications:list")


@login_required
@require_POST
def delete(request, pk):
    get_object_or_404(Notification, pk=pk, user=request.user).delete()
    return redirect(request.POST.get("next") or "notifications:list")