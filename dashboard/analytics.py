"""Analytics aggregation and safe CSV export helpers for Support Hub."""

import csv
from datetime import timedelta

from django.db.models import (
    BooleanField,
    Case,
    Count,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone

from applications.models import Application
from tickets.models import Ticket, TicketHistory


def _sanitize_csv_cell(value) -> str:
    """Prevent spreadsheet formula injection in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def compute_avg_resolution_hours(queryset) -> float | None:
    """Compute average resolution time in hours across SQLite and PostgreSQL."""
    durations = []
    rows = queryset.filter(resolved_at__isnull=False).values_list(
        "created_at", "resolved_at"
    )
    for created_at, resolved_at in rows:
        if created_at and resolved_at and resolved_at >= created_at:
            durations.append((resolved_at - created_at).total_seconds() / 3600.0)
    if not durations:
        return None
    return round(sum(durations) / len(durations), 1)


def annotate_ticket_attention(queryset):
    """Annotate tickets with whether they await admin action after customer interaction."""
    latest_history = TicketHistory.objects.filter(ticket=OuterRef("pk")).order_by(
        "-created_at", "-id"
    )
    return queryset.annotate(
        latest_actor_role=Subquery(latest_history.values("actor__role")[:1]),
    ).annotate(
        needs_admin_attention=Case(
            When(
                status__in=[Ticket.Status.NEW, Ticket.Status.REOPENED],
                then=Value(True),
            ),
            When(latest_actor_role="customer", then=Value(True)),
            default=Value(False),
            output_field=BooleanField(),
        ),
        attention_rank=Case(
            When(
                status__in=[Ticket.Status.NEW, Ticket.Status.REOPENED],
                then=Value(0),
            ),
            When(latest_actor_role="customer", then=Value(0)),
            default=Value(1),
            output_field=IntegerField(),
        ),
    )


def get_recent_tickets_for_admin(limit: int = 10):
    """Return recent tickets with new, reopened, and customer-updated tickets on top."""
    return annotate_ticket_attention(
        Ticket.objects.select_related("application", "customer")
    ).order_by("attention_rank", "-updated_at", "-created_at")[:limit]


def build_analytics_payload(days: int | None = 30, app_slug: str = "") -> dict:
    """Build structured datasets ready for Chart.js rendering."""
    qs = Ticket.objects.select_related("application")

    if days and days > 0:
        cutoff = timezone.now() - timedelta(days=days)
        qs = qs.filter(created_at__gte=cutoff)

    if app_slug:
        qs = qs.filter(application__slug=app_slug)

    # Status breakdown
    status_counts_raw = dict(
        qs.values_list("status").annotate(total=Count("id")).values_list("status", "total")
    )
    status_labels = [label for _, label in Ticket.Status.choices]
    status_data = [status_counts_raw.get(val, 0) for val, _ in Ticket.Status.choices]

    # Priority breakdown
    priority_counts_raw = dict(
        qs.values_list("priority").annotate(total=Count("id")).values_list("priority", "total")
    )
    priority_labels = [label for _, label in Ticket.Priority.choices]
    priority_data = [priority_counts_raw.get(val, 0) for val, _ in Ticket.Priority.choices]

    # Category breakdown
    category_counts_raw = dict(
        qs.values_list("category").annotate(total=Count("id")).values_list("category", "total")
    )
    category_labels = [label for _, label in Ticket.Category.choices]
    category_data = [category_counts_raw.get(val, 0) for val, _ in Ticket.Category.choices]

    # Application breakdown
    app_rows = (
        qs.values("application__name")
        .annotate(
            total=Count("id"),
            open_count=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
            resolved_count=Count(
                "id", filter=Q(status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED])
            ),
        )
        .order_by("-total", "application__name")
    )
    app_labels = [row["application__name"] for row in app_rows]
    app_data = [row["total"] for row in app_rows]

    # Daily submission trend
    trend_rows = (
        qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("day")
    )
    trend_labels = [row["day"].strftime("%Y-%m-%d") for row in trend_rows if row["day"]]
    trend_data = [row["total"] for row in trend_rows if row["day"]]

    total_tickets = qs.count()
    resolved_count = qs.filter(
        status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED]
    ).count()
    open_count = qs.filter(status__in=Ticket.OPEN_STATUSES).count()
    avg_resolution_hours = compute_avg_resolution_hours(qs)

    return {
        "summary": {
            "total_tickets": total_tickets,
            "open_count": open_count,
            "resolved_count": resolved_count,
            "avg_resolution_hours": avg_resolution_hours,
        },
        "app_rows": list(app_rows),
        "charts": {
            "status": {"labels": status_labels, "data": status_data},
            "priority": {"labels": priority_labels, "data": priority_data},
            "category": {"labels": category_labels, "data": category_data},
            "applications": {"labels": app_labels, "data": app_data},
            "trend": {"labels": trend_labels, "data": trend_data},
        },
    }


def export_tickets_csv_response(queryset, filename: str = "supporthub-tickets.csv") -> HttpResponse:
    """Return a formula-injection-safe CSV download of the given Ticket queryset."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["X-Content-Type-Options"] = "nosniff"

    writer = csv.writer(response)
    writer.writerow(
        [
            "Ticket Number",
            "Application",
            "Version",
            "Customer Name",
            "Customer Email",
            "Subject",
            "Category",
            "Priority",
            "Status",
            "Created At",
            "Updated At",
            "Resolved At",
        ]
    )

    for ticket in queryset.select_related("application", "customer"):
        writer.writerow(
            [
                _sanitize_csv_cell(ticket.ticket_number),
                _sanitize_csv_cell(ticket.application.name),
                _sanitize_csv_cell(ticket.app_version),
                _sanitize_csv_cell(ticket.customer.display_name),
                _sanitize_csv_cell(ticket.customer.email),
                _sanitize_csv_cell(ticket.subject),
                _sanitize_csv_cell(ticket.get_category_display()),
                _sanitize_csv_cell(ticket.get_priority_display()),
                _sanitize_csv_cell(ticket.get_status_display()),
                ticket.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                ticket.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                ticket.resolved_at.strftime("%Y-%m-%d %H:%M:%S") if ticket.resolved_at else "",
            ]
        )

    return response
