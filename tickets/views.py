"""Views for ticket submission, listing, discussion, status updates, and secure attachments."""

import json
import mimetypes
import os

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods

from accounts.permissions import admin_required, customer_required
from applications.models import Application
from notifications.services import (
    notify_admin_reply,
    notify_customer_reply,
    notify_new_ticket,
    notify_status_change,
)

from .forms import TicketCreateForm, TicketMetaUpdateForm, TicketReplyForm
from .models import Ticket, TicketAttachment, TicketComment, TicketHistory
from .validators import get_max_attachment_bytes

User = get_user_model()

SAFE_INLINE_IMAGE_EXTS = {".png", ".jpg", ".jpeg"}


SORT_CHOICES = [
    ("-created_at", "Newest first"),
    ("created_at", "Oldest first"),
    ("-updated_at", "Recently updated"),
    ("highest_priority", "Highest priority"),
]


def apply_ticket_filters(queryset, params, include_customer_search: bool = False):
    """Apply shared search, facet, date range, and sort filters to a Ticket queryset."""
    query = (params.get("q") or "").strip()
    status_val = (params.get("status") or "").strip()
    priority_val = (params.get("priority") or "").strip()
    category_val = (params.get("category") or "").strip()
    app_slug = (params.get("application") or "").strip()
    customer_id = (params.get("customer") or "").strip()
    date_from_raw = (params.get("date_from") or "").strip()
    date_to_raw = (params.get("date_to") or "").strip()
    sort_val = (params.get("sort") or "-created_at").strip()

    if query:
        q_filter = Q(ticket_number__icontains=query) | Q(subject__icontains=query)
        if include_customer_search:
            q_filter |= (
                Q(customer__email__icontains=query)
                | Q(customer__first_name__icontains=query)
                | Q(customer__last_name__icontains=query)
            )
        queryset = queryset.filter(q_filter)

    if status_val in Ticket.Status.values:
        queryset = queryset.filter(status=status_val)

    if priority_val in Ticket.Priority.values:
        queryset = queryset.filter(priority=priority_val)

    if category_val in Ticket.Category.values:
        queryset = queryset.filter(category=category_val)

    if app_slug:
        queryset = queryset.filter(application__slug=app_slug)

    if include_customer_search and customer_id.isdigit():
        queryset = queryset.filter(customer_id=int(customer_id))

    parsed_from = parse_date(date_from_raw) if date_from_raw else None
    if parsed_from:
        queryset = queryset.filter(created_at__date__gte=parsed_from)

    parsed_to = parse_date(date_to_raw) if date_to_raw else None
    if parsed_to:
        queryset = queryset.filter(created_at__date__lte=parsed_to)

    if sort_val == "highest_priority":
        queryset = queryset.annotate(
            priority_rank=Case(
                When(priority=Ticket.Priority.CRITICAL, then=Value(0)),
                When(priority=Ticket.Priority.HIGH, then=Value(1)),
                When(priority=Ticket.Priority.MEDIUM, then=Value(2)),
                default=Value(3),
                output_field=IntegerField(),
            )
        ).order_by("priority_rank", "-created_at")
    elif sort_val in {"created_at", "-created_at", "-updated_at"}:
        queryset = queryset.order_by(sort_val)
    else:
        sort_val = "-created_at"
        queryset = queryset.order_by("-created_at")

    filter_state = {
        "q": query,
        "status": status_val,
        "priority": priority_val,
        "category": category_val,
        "application": app_slug,
        "customer": customer_id,
        "date_from": date_from_raw if parsed_from else "",
        "date_to": date_to_raw if parsed_to else "",
        "sort": sort_val,
    }
    return queryset, filter_state


def _save_attachments(ticket, user, files, comment=None, log_history: bool = True):
    """Persist validated uploaded files and optionally record audit history."""
    saved = []
    for uploaded in files:
        filename = os.path.basename(getattr(uploaded, "name", "file"))[:255]
        content_type = (
            getattr(uploaded, "content_type", "")
            or mimetypes.guess_type(filename)[0]
            or "application/octet-stream"
        )[:120]
        attachment = TicketAttachment.objects.create(
            ticket=ticket,
            comment=comment,
            uploaded_by=user,
            file=uploaded,
            original_filename=filename,
            file_size=getattr(uploaded, "size", 0) or 0,
            content_type=content_type,
        )
        saved.append(attachment)
        if log_history:
            TicketHistory.objects.create(
                ticket=ticket,
                actor=user,
                action=TicketHistory.Action.ATTACHMENT_UPLOADED,
                new_value=filename[:255],
                description=f"Uploaded attachment '{filename}'.",
            )
    return saved


@customer_required
def customer_ticket_list(request):
    """Customer's personal ticket list with search and status/app/priority filters."""
    base_qs = Ticket.objects.filter(customer=request.user).select_related("application")
    filtered_qs, filters = apply_ticket_filters(base_qs, request.GET)

    paginator = Paginator(filtered_qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    total_count = base_qs.count()
    open_count = base_qs.filter(status__in=Ticket.OPEN_STATUSES).count()
    in_progress_count = base_qs.filter(status=Ticket.Status.IN_PROGRESS).count()
    resolved_count = base_qs.filter(
        status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED]
    ).count()

    applications = (
        Application.objects.filter(
            Q(is_active=True) | Q(tickets__customer=request.user)
        )
        .distinct()
        .order_by("name")
    )

    return render(
        request,
        "tickets/customer_list.html",
        {
            "page_obj": page_obj,
            "tickets": page_obj.object_list,
            "filters": filters,
            "status_choices": Ticket.Status.choices,
            "priority_choices": Ticket.Priority.choices,
            "category_choices": Ticket.Category.choices,
            "sort_choices": SORT_CHOICES,
            "applications": applications,
            "total_count": total_count,
            "open_count": open_count,
            "in_progress_count": in_progress_count,
            "resolved_count": resolved_count,
        },
    )


@customer_required
@require_http_methods(["GET", "POST"])
def customer_ticket_create(request):
    """Allow customers to submit a new ticket with validated attachments."""
    initial = {}
    preselected_slug = (request.GET.get("app") or "").strip()
    if preselected_slug:
        pre_app = Application.objects.filter(
            slug=preselected_slug, is_active=True
        ).first()
        if pre_app:
            initial["application"] = pre_app
            initial["app_version"] = pre_app.current_version

    active_apps = Application.objects.filter(is_active=True).order_by("name")
    app_versions = {str(app.id): app.current_version for app in active_apps}

    form = TicketCreateForm(
        request.POST or None,
        request.FILES or None,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        uploaded_files = form.cleaned_data.get("attachments", [])
        with transaction.atomic():
            ticket = form.save(commit=False)
            ticket.customer = request.user
            ticket.status = Ticket.Status.NEW
            if not ticket.app_version.strip():
                ticket.app_version = ticket.application.current_version
            ticket.save()

            TicketHistory.objects.create(
                ticket=ticket,
                actor=request.user,
                action=TicketHistory.Action.CREATED,
                new_value=ticket.get_status_display(),
                description=f"Ticket {ticket.ticket_number} submitted for {ticket.application.name}.",
            )
            if uploaded_files:
                _save_attachments(ticket, request.user, uploaded_files)

        notify_new_ticket(ticket)
        messages.success(
            request,
            f"Ticket {ticket.ticket_number} has been submitted successfully.",
        )
        return redirect("tickets:customer_detail", ticket_number=ticket.ticket_number)

    max_mb = get_max_attachment_bytes() // (1024 * 1024)
    return render(
        request,
        "tickets/customer_create.html",
        {
            "form": form,
            "has_active_apps": active_apps.exists(),
            "app_versions_json": json.dumps(app_versions),
            "max_attachment_mb": max_mb,
        },
    )


@customer_required
@require_http_methods(["GET", "POST"])
def customer_ticket_detail(request, ticket_number):
    """Customer ticket detail, public discussion, attachments, and replies."""
    ticket = get_object_or_404(
        Ticket.objects.select_related("application", "customer"),
        ticket_number=ticket_number,
        customer=request.user,
    )

    can_reply = ticket.is_open
    reply_form = TicketReplyForm(
        request.POST or None,
        request.FILES or None,
        allow_internal=False,
    )

    if request.method == "POST":
        if not can_reply:
            messages.warning(
                request,
                "This ticket cannot receive replies in its current status. Reopen it first if needed.",
            )
            return redirect("tickets:customer_detail", ticket_number=ticket.ticket_number)

        if reply_form.is_valid():
            uploaded_files = reply_form.cleaned_data.get("attachments", [])
            with transaction.atomic():
                comment = TicketComment.objects.create(
                    ticket=ticket,
                    author=request.user,
                    body=reply_form.cleaned_data["body"],
                    is_internal=False,
                )
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action=TicketHistory.Action.CUSTOMER_REPLIED,
                    description="Customer posted a reply.",
                )
                if uploaded_files:
                    _save_attachments(ticket, request.user, uploaded_files, comment=comment)

                # Move back to In Progress when customer responds to Waiting for User
                if ticket.status == Ticket.Status.WAITING_FOR_USER:
                    old_status = ticket.get_status_display()
                    ticket.status = Ticket.Status.IN_PROGRESS
                    ticket.save()
                    TicketHistory.objects.create(
                        ticket=ticket,
                        actor=request.user,
                        action=TicketHistory.Action.STATUS_CHANGED,
                        field_name="status",
                        old_value=old_status,
                        new_value=ticket.get_status_display(),
                        description="Status moved to In Progress after customer reply.",
                    )
                else:
                    ticket.save(update_fields=["updated_at"])

            notify_customer_reply(ticket, comment)
            messages.success(request, "Your reply has been posted.")
            return redirect("tickets:customer_detail", ticket_number=ticket.ticket_number)

    comments = (
        ticket.comments.filter(is_internal=False)
        .select_related("author")
        .prefetch_related("attachments")
        .order_by("created_at")
    )
    attachments = (
        ticket.attachments.filter(Q(comment__isnull=True) | Q(comment__is_internal=False))
        .select_related("uploaded_by")
        .order_by("created_at")
    )
    history_entries = ticket.history.exclude(
        action=TicketHistory.Action.INTERNAL_NOTE
    ).select_related("actor")

    max_mb = get_max_attachment_bytes() // (1024 * 1024)
    return render(
        request,
        "tickets/customer_detail.html",
        {
            "ticket": ticket,
            "comments": comments,
            "attachments": attachments,
            "history_entries": history_entries,
            "reply_form": reply_form,
            "can_reply": can_reply,
            "max_attachment_mb": max_mb,
        },
    )


@customer_required
@require_http_methods(["POST"])
def customer_ticket_reopen(request, ticket_number):
    """Allow ticket owner to reopen eligible resolved (Fixed/Closed) tickets."""
    ticket = get_object_or_404(
        Ticket,
        ticket_number=ticket_number,
        customer=request.user,
    )
    if not ticket.can_reopen:
        messages.warning(
            request,
            "Only Fixed or Closed tickets can be reopened.",
        )
        return redirect("tickets:customer_detail", ticket_number=ticket.ticket_number)

    reason = (request.POST.get("reason") or "").strip()
    with transaction.atomic():
        old_status = ticket.get_status_display()
        ticket.status = Ticket.Status.REOPENED
        ticket.save()

        if reason:
            TicketComment.objects.create(
                ticket=ticket,
                author=request.user,
                body=f"Reopened ticket: {reason}",
                is_internal=False,
            )

        TicketHistory.objects.create(
            ticket=ticket,
            actor=request.user,
            action=TicketHistory.Action.REOPENED,
            field_name="status",
            old_value=old_status,
            new_value=ticket.get_status_display(),
            description=reason or "Ticket reopened by customer.",
        )

    notify_status_change(ticket, old_status, ticket.status, actor=request.user)
    messages.success(request, f"Ticket {ticket.ticket_number} has been reopened.")
    return redirect("tickets:customer_detail", ticket_number=ticket.ticket_number)


@admin_required
def admin_ticket_list(request):
    """Administrator ticket queue with search and multi-facet filtering."""
    base_qs = Ticket.objects.select_related("application", "customer")
    filtered_qs, filters = apply_ticket_filters(
        base_qs, request.GET, include_customer_search=True
    )

    paginator = Paginator(filtered_qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    applications = Application.objects.all().order_by("name")
    customers = User.objects.filter(role=User.Role.CUSTOMER).order_by(
        "first_name", "last_name", "email"
    )

    return render(
        request,
        "tickets/admin_list.html",
        {
            "page_obj": page_obj,
            "tickets": page_obj.object_list,
            "filters": filters,
            "status_choices": Ticket.Status.choices,
            "priority_choices": Ticket.Priority.choices,
            "category_choices": Ticket.Category.choices,
            "sort_choices": SORT_CHOICES,
            "applications": applications,
            "customers": customers,
            "total_filtered": page_obj.paginator.count,
        },
    )


@admin_required
@require_http_methods(["GET", "POST"])
def admin_ticket_detail(request, ticket_number):
    """Administrator ticket console: status/priority updates, replies, notes, attachments, history."""
    ticket = get_object_or_404(
        Ticket.objects.select_related("application", "customer"),
        ticket_number=ticket_number,
    )

    old_status = ticket.status
    old_status_label = ticket.get_status_display()
    old_priority = ticket.priority
    old_priority_label = ticket.get_priority_display()

    action_type = request.POST.get("action_type", "")
    reply_form = TicketReplyForm(
        request.POST if action_type == "reply" else None,
        request.FILES if action_type == "reply" else None,
        allow_internal=True,
    )
    meta_form = TicketMetaUpdateForm(
        request.POST if action_type == "update_meta" else None,
        instance=ticket,
    )

    if request.method == "POST":
        if action_type == "update_meta" and meta_form.is_valid():
            with transaction.atomic():
                updated = meta_form.save()
                changed = False

                if updated.status != old_status:
                    changed = True
                    hist_action = (
                        TicketHistory.Action.CLOSED
                        if updated.status == Ticket.Status.CLOSED
                        else TicketHistory.Action.STATUS_CHANGED
                    )
                    TicketHistory.objects.create(
                        ticket=updated,
                        actor=request.user,
                        action=hist_action,
                        field_name="status",
                        old_value=old_status_label,
                        new_value=updated.get_status_display(),
                        description=(
                            f"Status changed from {old_status_label} to "
                            f"{updated.get_status_display()}."
                        ),
                    )

                if updated.priority != old_priority:
                    changed = True
                    TicketHistory.objects.create(
                        ticket=updated,
                        actor=request.user,
                        action=TicketHistory.Action.PRIORITY_CHANGED,
                        field_name="priority",
                        old_value=old_priority_label,
                        new_value=updated.get_priority_display(),
                        description=(
                            f"Priority changed from {old_priority_label} to "
                            f"{updated.get_priority_display()}."
                        ),
                    )

            if changed:
                if updated.status != old_status:
                    notify_status_change(
                        updated,
                        old_status_label,
                        updated.status,
                        actor=request.user,
                    )
                messages.success(request, "Ticket status/priority updated.")
            else:
                messages.info(request, "No changes were detected.")
            return redirect("tickets:admin_detail", ticket_number=ticket.ticket_number)

        if action_type == "reply" and reply_form.is_valid():
            is_internal = bool(reply_form.cleaned_data.get("is_internal", False))
            uploaded_files = reply_form.cleaned_data.get("attachments", [])

            with transaction.atomic():
                comment = TicketComment.objects.create(
                    ticket=ticket,
                    author=request.user,
                    body=reply_form.cleaned_data["body"],
                    is_internal=is_internal,
                )
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action=(
                        TicketHistory.Action.INTERNAL_NOTE
                        if is_internal
                        else TicketHistory.Action.ADMIN_REPLIED
                    ),
                    description=(
                        "Administrator added a private internal note."
                        if is_internal
                        else "Administrator posted a public reply."
                    ),
                )
                if uploaded_files:
                    _save_attachments(
                        ticket,
                        request.user,
                        uploaded_files,
                        comment=comment,
                        log_history=not is_internal,
                    )
                ticket.save(update_fields=["updated_at"])

            notify_admin_reply(ticket, comment)
            messages.success(
                request,
                "Internal note saved." if is_internal else "Reply sent to customer.",
            )
            return redirect("tickets:admin_detail", ticket_number=ticket.ticket_number)

    comments = (
        ticket.comments.select_related("author")
        .prefetch_related("attachments")
        .order_by("created_at")
    )
    attachments = (
        ticket.attachments.select_related("uploaded_by", "comment")
        .order_by("created_at")
    )
    history_entries = ticket.history.select_related("actor")
    max_mb = get_max_attachment_bytes() // (1024 * 1024)

    return render(
        request,
        "tickets/admin_detail.html",
        {
            "ticket": ticket,
            "comments": comments,
            "attachments": attachments,
            "history_entries": history_entries,
            "reply_form": reply_form,
            "meta_form": meta_form,
            "max_attachment_mb": max_mb,
        },
    )


@login_required
def attachment_download(request, attachment_id):
    """Serve private ticket attachments only to the ticket owner or administrator."""
    if not request.user.is_active:
        raise PermissionDenied("Inactive account.")

    attachment = get_object_or_404(
        TicketAttachment.objects.select_related("ticket", "comment"),
        pk=attachment_id,
    )

    is_authorized = (
        request.user.is_admin or attachment.ticket.customer_id == request.user.id
    )
    if not is_authorized:
        raise PermissionDenied("You do not have permission to access this attachment.")

    # Never allow customers to download files attached to private internal notes
    if (
        attachment.comment is not None
        and attachment.comment.is_internal
        and not request.user.is_admin
    ):
        raise PermissionDenied("You do not have permission to access this attachment.")

    if not attachment.file or not attachment.file.storage.exists(attachment.file.name):
        raise Http404("Attachment file not found.")

    _, ext = os.path.splitext(attachment.original_filename)
    ext = ext.lower()
    inline_requested = request.GET.get("inline") == "1"
    allow_inline = inline_requested and ext in SAFE_INLINE_IMAGE_EXTS

    content_type = attachment.content_type or "application/octet-stream"
    response = FileResponse(
        attachment.file.open("rb"),
        as_attachment=not allow_inline,
        filename=attachment.original_filename,
        content_type=content_type,
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
