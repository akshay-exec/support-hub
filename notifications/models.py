"""
In-app and email notification tracking models for Support Hub.
"""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Represents an in-app notification (and optional email delivery record)."""

    class EventType(models.TextChoices):
        NEW_TICKET = "new_ticket", "New Ticket Submitted"
        ADMIN_REPLIED = "admin_replied", "Administrator Replied"
        CUSTOMER_REPLIED = "customer_replied", "Customer Replied"
        STATUS_CHANGED = "status_changed", "Ticket Status Changed"
        INFO_REQUESTED = "info_requested", "Additional Information Requested"
        TICKET_FIXED = "ticket_fixed", "Ticket Marked as Fixed"
        TICKET_CLOSED = "ticket_closed", "Ticket Closed"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    ticket = models.ForeignKey(
        "tickets.Ticket",
        on_delete=models.CASCADE,
        related_name="notifications",
        blank=True,
        null=True,
    )
    event_type = models.CharField(
        max_length=40,
        choices=EventType.choices,
        db_index=True,
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]
        verbose_name = "notification"
        verbose_name_plural = "notifications"

    def __str__(self) -> str:
        return f"{self.title} -> {self.recipient.email}"
