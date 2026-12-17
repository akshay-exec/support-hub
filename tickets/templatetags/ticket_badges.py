"""Template tags for consistent ticket status, priority, and category badges."""

from django import template
from django.utils.html import format_html

register = template.Library()

STATUS_BADGE_MAP = {
    "new": ("bg-primary bg-opacity-10 text-primary border-primary border-opacity-25", "bi-stars"),
    "acknowledged": ("bg-info bg-opacity-10 text-info-emphasis border-info border-opacity-25", "bi-eye"),
    "in_progress": ("bg-warning bg-opacity-15 text-warning-emphasis border-warning border-opacity-25", "bi-gear"),
    "waiting_for_user": ("bg-secondary bg-opacity-15 text-dark border-secondary border-opacity-25", "bi-hourglass-split"),
    "fixed": ("bg-success bg-opacity-10 text-success border-success border-opacity-25", "bi-check-circle"),
    "closed": ("bg-dark bg-opacity-10 text-dark border-dark border-opacity-25", "bi-lock"),
    "rejected": ("bg-danger bg-opacity-10 text-danger border-danger border-opacity-25", "bi-x-circle"),
    "reopened": ("bg-warning bg-opacity-25 text-dark border-warning border-opacity-50", "bi-arrow-counterclockwise"),
}

PRIORITY_BADGE_MAP = {
    "low": ("bg-light text-secondary border", "bi-arrow-down"),
    "medium": ("bg-info bg-opacity-10 text-info-emphasis border-info border-opacity-25", "bi-dash"),
    "high": ("bg-warning bg-opacity-15 text-warning-emphasis border-warning border-opacity-50", "bi-arrow-up"),
    "critical": ("bg-danger text-white border-danger", "bi-exclamation-triangle-fill"),
}


@register.simple_tag
def status_badge(ticket):
    css, icon = STATUS_BADGE_MAP.get(
        ticket.status,
        ("bg-light text-secondary border", "bi-circle"),
    )
    return format_html(
        '<span class="badge border {} d-inline-flex align-items-center gap-1">'
        '<i class="bi {}"></i>{}</span>',
        css,
        icon,
        ticket.get_status_display(),
    )


@register.simple_tag
def priority_badge(ticket):
    css, icon = PRIORITY_BADGE_MAP.get(
        ticket.priority,
        ("bg-light text-secondary border", "bi-dash"),
    )
    return format_html(
        '<span class="badge border {} d-inline-flex align-items-center gap-1">'
        '<i class="bi {}"></i>{}</span>',
        css,
        icon,
        ticket.get_priority_display(),
    )
