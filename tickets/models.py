"""
Ticket, comment, attachment, and audit history models for Support Hub.
"""

import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import IntegrityError, models, transaction
from django.utils import timezone


def get_private_storage():
    """Return a FileSystemStorage rooted outside public MEDIA_ROOT."""
    return FileSystemStorage(location=settings.PRIVATE_STORAGE_ROOT)


def ticket_attachment_upload_path(instance, filename: str) -> str:
    """Generate a collision-free, non-guessable upload path for attachments."""
    _, ext = os.path.splitext(filename)
    safe_ext = ext.lower()[:16]
    ticket_ref = instance.ticket.ticket_number if instance.ticket_id else "pending"
    return f"attachments/{ticket_ref}/{uuid.uuid4().hex}{safe_ext}"


class Ticket(models.Model):
    """Customer-submitted bug report, error, feature request, or support inquiry."""

    class Category(models.TextChoices):
        BUG = "bug", "Bug"
        ERROR = "error", "Error"
        FEATURE_REQUEST = "feature_request", "Feature Request"
        GENERAL_SUPPORT = "general_support", "General Support"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        NEW = "new", "New"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        IN_PROGRESS = "in_progress", "In Progress"
        WAITING_FOR_USER = "waiting_for_user", "Waiting for User"
        FIXED = "fixed", "Fixed"
        CLOSED = "closed", "Closed"
        REJECTED = "rejected", "Rejected"
        REOPENED = "reopened", "Reopened"

    OPEN_STATUSES = {
        Status.NEW,
        Status.ACKNOWLEDGED,
        Status.IN_PROGRESS,
        Status.WAITING_FOR_USER,
        Status.REOPENED,
    }
    REOPENABLE_STATUSES = {
        Status.FIXED,
        Status.CLOSED,
    }

    ticket_number = models.CharField(
        max_length=25,
        unique=True,
        editable=False,
        db_index=True,
    )
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.BUG,
        db_index=True,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )
    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    app_version = models.CharField(max_length=50, blank=True)
    expected_result = models.TextField(blank=True)
    actual_result = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    closed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["priority", "-created_at"]),
            models.Index(fields=["customer", "-created_at"]),
            models.Index(fields=["application", "status"]),
        ]
        verbose_name = "ticket"
        verbose_name_plural = "tickets"

    @classmethod
    def _next_ticket_number(cls) -> str:
        year = timezone.now().year
        prefix = f"SUP-{year}-"
        latest = (
            cls.objects.filter(ticket_number__startswith=prefix)
            .order_by("-ticket_number")
            .values_list("ticket_number", flat=True)
            .first()
        )
        if latest:
            try:
                last_seq = int(latest.rsplit("-", 1)[-1])
            except (ValueError, IndexError):
                last_seq = 0
        else:
            last_seq = 0
        return f"{prefix}{last_seq + 1:05d}"

    def save(self, *args, **kwargs):
        now = timezone.now()
        if self.status == self.Status.FIXED and self.resolved_at is None:
            self.resolved_at = now
        elif self.status == self.Status.CLOSED and self.closed_at is None:
            self.closed_at = now
        elif self.status == self.Status.REOPENED:
            self.closed_at = None

        if not self.ticket_number:
            for attempt in range(5):
                try:
                    with transaction.atomic():
                        self.ticket_number = self._next_ticket_number()
                        return super().save(*args, **kwargs)
                except IntegrityError:
                    if attempt == 4:
                        raise
                    self.ticket_number = ""
        return super().save(*args, **kwargs)

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN_STATUSES

    @property
    def can_reopen(self) -> bool:
        return self.status in self.REOPENABLE_STATUSES

    def __str__(self) -> str:
        return f"[{self.ticket_number}] {self.subject}"


class TicketComment(models.Model):
    """Public replies and private administrator internal notes on a ticket."""

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_comments",
    )
    body = models.TextField()
    is_internal = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Internal notes are only visible to the administrator.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "ticket comment"
        verbose_name_plural = "ticket comments"

    def __str__(self) -> str:
        visibility = "Internal" if self.is_internal else "Public"
        return f"{visibility} comment on {self.ticket.ticket_number} by {self.author.email}"


class TicketAttachment(models.Model):
    """Protected file attachments (screenshots, logs, PDFs, MP4s) on a ticket."""

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    comment = models.ForeignKey(
        TicketComment,
        on_delete=models.CASCADE,
        related_name="attachments",
        blank=True,
        null=True,
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_attachments",
    )
    file = models.FileField(
        upload_to=ticket_attachment_upload_path,
        storage=get_private_storage,
    )
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField(default=0)
    content_type = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "ticket attachment"
        verbose_name_plural = "ticket attachments"

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.ticket.ticket_number})"


class TicketHistory(models.Model):
    """Immutable audit trail of important lifecycle events for a ticket."""

    class Action(models.TextChoices):
        CREATED = "created", "Ticket Created"
        STATUS_CHANGED = "status_changed", "Status Changed"
        PRIORITY_CHANGED = "priority_changed", "Priority Changed"
        ADMIN_REPLIED = "admin_replied", "Administrator Replied"
        CUSTOMER_REPLIED = "customer_replied", "Customer Replied"
        INTERNAL_NOTE = "internal_note", "Internal Note Added"
        ATTACHMENT_UPLOADED = "attachment_uploaded", "Attachment Uploaded"
        REOPENED = "reopened", "Ticket Reopened"
        CLOSED = "closed", "Ticket Closed"
        UPDATED = "updated", "Ticket Updated"

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="history",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ticket_history_events",
    )
    action = models.CharField(
        max_length=30,
        choices=Action.choices,
        db_index=True,
    )
    field_name = models.CharField(max_length=50, blank=True)
    old_value = models.CharField(max_length=255, blank=True)
    new_value = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["ticket", "-created_at"]),
        ]
        verbose_name = "ticket history entry"
        verbose_name_plural = "ticket history entries"

    def __str__(self) -> str:
        return f"{self.ticket.ticket_number} - {self.get_action_display()}"
