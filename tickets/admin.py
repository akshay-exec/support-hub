"""Django admin configuration for Ticket, Comment, Attachment, and History models."""

from django.contrib import admin

from .models import Ticket, TicketAttachment, TicketComment, TicketHistory


class TicketCommentInline(admin.TabularInline):
    model = TicketComment
    extra = 0
    readonly_fields = ("author", "created_at")


class TicketAttachmentInline(admin.TabularInline):
    model = TicketAttachment
    extra = 0
    readonly_fields = ("uploaded_by", "original_filename", "file_size", "created_at")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number",
        "subject",
        "application",
        "customer",
        "category",
        "priority",
        "status",
        "created_at",
    )
    list_filter = ("status", "priority", "category", "application")
    search_fields = ("ticket_number", "subject", "description", "customer__email")
    readonly_fields = ("ticket_number", "created_at", "updated_at", "resolved_at", "closed_at")
    inlines = [TicketCommentInline, TicketAttachmentInline]


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ("ticket", "author", "is_internal", "created_at")
    list_filter = ("is_internal", "created_at")
    search_fields = ("ticket__ticket_number", "author__email", "body")


@admin.register(TicketAttachment)
class TicketAttachmentAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "ticket", "uploaded_by", "file_size", "created_at")
    search_fields = ("original_filename", "ticket__ticket_number", "uploaded_by__email")


@admin.register(TicketHistory)
class TicketHistoryAdmin(admin.ModelAdmin):
    list_display = ("ticket", "action", "actor", "field_name", "old_value", "new_value", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("ticket__ticket_number", "description", "actor__email")
    readonly_fields = ("ticket", "actor", "action", "field_name", "old_value", "new_value", "description", "created_at")
