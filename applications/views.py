"""Views for administrator application management and customer application catalog."""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.permissions import admin_required, customer_required

from .forms import ApplicationForm
from .models import Application


@admin_required
def admin_application_list(request):
    """Administrator list of all applications with search and status filtering."""
    query = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "all").strip().lower()

    apps_qs = Application.objects.annotate(ticket_count=Count("tickets")).order_by("name")

    if query:
        apps_qs = apps_qs.filter(
            Q(name__icontains=query)
            | Q(slug__icontains=query)
            | Q(description__icontains=query)
            | Q(current_version__icontains=query)
        )

    if status_filter == "active":
        apps_qs = apps_qs.filter(is_active=True)
    elif status_filter == "inactive":
        apps_qs = apps_qs.filter(is_active=False)

    total_count = Application.objects.count()
    active_count = Application.objects.filter(is_active=True).count()
    inactive_count = total_count - active_count

    return render(
        request,
        "applications/admin_list.html",
        {
            "applications": apps_qs,
            "query": query,
            "status_filter": status_filter,
            "total_count": total_count,
            "active_count": active_count,
            "inactive_count": inactive_count,
        },
    )


@admin_required
@require_http_methods(["GET", "POST"])
def admin_application_create(request):
    """Register a new supported software application."""
    form = ApplicationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        app = form.save()
        messages.success(request, f"Application '{app.name}' has been created.")
        return redirect("applications:admin_list")

    return render(
        request,
        "applications/admin_form.html",
        {"form": form, "is_edit": False},
    )


@admin_required
@require_http_methods(["GET", "POST"])
def admin_application_edit(request, slug):
    """Update an existing software application and its version/release details."""
    application = get_object_or_404(Application, slug=slug)
    form = ApplicationForm(
        request.POST or None,
        request.FILES or None,
        instance=application,
    )
    if request.method == "POST" and form.is_valid():
        updated_app = form.save()
        messages.success(request, f"Application '{updated_app.name}' has been updated.")
        return redirect("applications:admin_list")

    return render(
        request,
        "applications/admin_form.html",
        {"form": form, "application": application, "is_edit": True},
    )


@admin_required
@require_http_methods(["POST"])
def admin_application_toggle_active(request, slug):
    """Activate or deactivate an application via POST."""
    application = get_object_or_404(Application, slug=slug)
    application.is_active = not application.is_active
    application.save(update_fields=["is_active", "updated_at"])
    state_label = "activated" if application.is_active else "deactivated"
    messages.success(request, f"Application '{application.name}' has been {state_label}.")
    return redirect("applications:admin_list")


@customer_required
def customer_application_list(request):
    """Customer-facing catalog showing only active applications."""
    query = (request.GET.get("q") or "").strip()
    apps_qs = Application.objects.filter(is_active=True).order_by("name")
    if query:
        apps_qs = apps_qs.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "applications/customer_list.html",
        {"applications": apps_qs, "query": query},
    )


@customer_required
def customer_application_detail(request, slug):
    """Customer-facing detail view for an active application only."""
    application = get_object_or_404(Application, slug=slug, is_active=True)
    return render(
        request,
        "applications/customer_detail.html",
        {"application": application},
    )
