"""In-app notification inbox and read-status management views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import Notification


@login_required
def notification_list(request):
    """Display the authenticated user's in-app notifications."""
    filter_mode = (request.GET.get("filter") or "all").strip().lower()
    base_qs = Notification.objects.filter(recipient=request.user).select_related(
        "ticket", "ticket__application"
    )
    if filter_mode == "unread":
        filtered_qs = base_qs.filter(is_read=False)
    else:
        filtered_qs = base_qs

    paginator = Paginator(filtered_qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    base_template = (
        "layouts/admin_base.html"
        if request.user.is_admin
        else "layouts/customer_base.html"
    )
    unread_count = base_qs.filter(is_read=False).count()

    return render(
        request,
        "notifications/list.html",
        {
            "base_template": base_template,
            "page_obj": page_obj,
            "notifications": page_obj.object_list,
            "filter_mode": filter_mode,
            "unread_count": unread_count,
            "total_count": base_qs.count(),
        },
    )


@login_required
def notification_open(request, notification_id):
    """Mark a notification read and redirect to its associated ticket."""
    notification = get_object_or_404(
        Notification.objects.select_related("ticket"),
        pk=notification_id,
        recipient=request.user,
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    if notification.ticket is not None:
        url_name = (
            "tickets:admin_detail"
            if request.user.is_admin
            else "tickets:customer_detail"
        )
        return redirect(url_name, ticket_number=notification.ticket.ticket_number)
    return redirect("notifications:list")


@login_required
@require_http_methods(["POST"])
def notification_mark_read(request, notification_id):
    """Mark a single notification as read via POST."""
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        recipient=request.user,
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    return redirect("notifications:list")


@login_required
@require_http_methods(["POST"])
def notification_mark_all_read(request):
    """Mark all unread notifications for the current user as read."""
    updated = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).update(is_read=True)
    if updated:
        messages.success(request, f"Marked {updated} notification(s) as read.")
    else:
        messages.info(request, "All notifications are already read.")
    return redirect("notifications:list")
