"""Django admin configuration for Notification model."""

from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "recipient", "event_type", "is_read", "email_sent", "created_at")
    list_filter = ("event_type", "is_read", "email_sent")
    search_fields = ("title", "message", "recipient__email", "ticket__ticket_number")
    readonly_fields = ("created_at", "email_sent_at")
