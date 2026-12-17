"""
Centralized service layer for creating in-app notifications and sending SMTP emails.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from dashboard.models import PlatformSettings
from tickets.models import Ticket

from .models import Notification

logger = logging.getLogger(__name__)
User = get_user_model()


def _get_active_admins():
    return User.objects.filter(role=User.Role.ADMIN, is_active=True)


def create_and_send_notification(
    *,
    recipient,
    event_type: str,
    title: str,
    message: str,
    ticket=None,
    send_email: bool = True,
) -> Notification:
    """Create an in-app Notification and optionally send an SMTP email."""
    notification = Notification.objects.create(
        recipient=recipient,
        ticket=ticket,
        event_type=event_type,
        title=title[:200],
        message=message,
    )

    if not send_email:
        return notification

    platform_settings = PlatformSettings.get_solo()
    if (
        not platform_settings.email_notifications_enabled
        or not recipient.email_notifications_enabled
        or not recipient.is_active
        or not recipient.email
    ):
        return notification

    ticket_path = ""
    if ticket is not None:
        url_name = "tickets:admin_detail" if recipient.is_admin else "tickets:customer_detail"
        ticket_path = reverse(url_name, args=[ticket.ticket_number])

    context = {
        "platform_name": platform_settings.platform_name,
        "recipient": recipient,
        "title": title,
        "message": message,
        "ticket": ticket,
        "ticket_path": ticket_path,
    }
    subject = f"[{platform_settings.platform_name}] {title}"
    text_body = render_to_string("notifications/emails/ticket_notification.txt", context)
    html_body = render_to_string("notifications/emails/ticket_notification.html", context)

    try:
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient.email],
        )
        email.attach_alternative(html_body, "text/html")
        sent_count = email.send(fail_silently=False)
        if sent_count > 0:
            notification.email_sent = True
            notification.email_sent_at = timezone.now()
            notification.save(update_fields=["email_sent", "email_sent_at"])
    except Exception:
        logger.exception(
            "Failed sending notification email (notification_id=%s, recipient=%s)",
            notification.pk,
            recipient.email,
        )

    return notification


def notify_new_ticket(ticket: Ticket) -> None:
    """Notify administrator(s) when a customer submits a new ticket."""
    title = f"New ticket {ticket.ticket_number}: {ticket.subject}"
    message = (
        f"{ticket.customer.display_name} submitted a new {ticket.get_priority_display()} "
        f"priority {ticket.get_category_display()} ticket for {ticket.application.name}."
    )
    for admin_user in _get_active_admins():
        create_and_send_notification(
            recipient=admin_user,
            event_type=Notification.EventType.NEW_TICKET,
            title=title,
            message=message,
            ticket=ticket,
        )


def notify_admin_reply(ticket: Ticket, comment) -> None:
    """Notify ticket owner when administrator posts a public reply."""
    if comment.is_internal:
        return
    title = f"Reply on {ticket.ticket_number}: {ticket.subject}"
    preview = comment.body[:240] + ("..." if len(comment.body) > 240 else "")
    message = f"Administrator replied: {preview}"
    create_and_send_notification(
        recipient=ticket.customer,
        event_type=Notification.EventType.ADMIN_REPLIED,
        title=title,
        message=message,
        ticket=ticket,
    )


def notify_customer_reply(ticket: Ticket, comment) -> None:
    """Notify administrator(s) when a customer replies to a ticket."""
    title = f"Customer reply on {ticket.ticket_number}"
    preview = comment.body[:240] + ("..." if len(comment.body) > 240 else "")
    message = f"{ticket.customer.display_name} replied: {preview}"
    for admin_user in _get_active_admins():
        create_and_send_notification(
            recipient=admin_user,
            event_type=Notification.EventType.CUSTOMER_REPLIED,
            title=title,
            message=message,
            ticket=ticket,
        )


def notify_status_change(ticket: Ticket, old_status_label: str, new_status: str, actor=None) -> None:
    """Notify customer (or admin on reopen) about ticket status transitions."""
    new_status_label = ticket.get_status_display()

    if new_status == Ticket.Status.REOPENED and actor and actor.is_customer:
        title = f"Ticket {ticket.ticket_number} reopened by customer"
        message = (
            f"{ticket.customer.display_name} reopened ticket {ticket.ticket_number} "
            f"({old_status_label} -> {new_status_label})."
        )
        for admin_user in _get_active_admins():
            create_and_send_notification(
                recipient=admin_user,
                event_type=Notification.EventType.STATUS_CHANGED,
                title=title,
                message=message,
                ticket=ticket,
            )
        return

    if new_status == Ticket.Status.WAITING_FOR_USER:
        event_type = Notification.EventType.INFO_REQUESTED
        title = f"Additional information requested on {ticket.ticket_number}"
        message = (
            f"Your ticket '{ticket.subject}' is waiting for additional details from you."
        )
    elif new_status == Ticket.Status.FIXED:
        event_type = Notification.EventType.TICKET_FIXED
        title = f"Ticket {ticket.ticket_number} marked as Fixed"
        message = (
            f"Your ticket '{ticket.subject}' has been marked as Fixed. "
            "If the issue persists, you can reopen it from the ticket page."
        )
    elif new_status == Ticket.Status.CLOSED:
        event_type = Notification.EventType.TICKET_CLOSED
        title = f"Ticket {ticket.ticket_number} closed"
        message = f"Your ticket '{ticket.subject}' has been closed."
    else:
        event_type = Notification.EventType.STATUS_CHANGED
        title = f"Status updated on {ticket.ticket_number}: {new_status_label}"
        message = (
            f"Ticket '{ticket.subject}' status changed from "
            f"{old_status_label} to {new_status_label}."
        )

    create_and_send_notification(
        recipient=ticket.customer,
        event_type=event_type,
        title=title,
        message=message,
        ticket=ticket,
    )
