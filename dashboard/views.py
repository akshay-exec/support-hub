"""Dashboard, customer management, and platform settings views."""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.permissions import admin_required, customer_required
from applications.models import Application
from tickets.models import Ticket, TicketHistory
from tickets.views import apply_ticket_filters

from .analytics import (
    build_analytics_payload,
    export_tickets_csv_response,
    get_recent_tickets_for_admin,
)
from .forms import AdminCustomerCreateForm, PlatformSettingsForm
from .models import PlatformSettings

User = get_user_model()


@require_http_methods(["GET"])
def home_dispatch_view(request):
    """Route authenticated users to their role-specific dashboard."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.is_admin:
        return redirect("dashboard:admin_home")
    return redirect("dashboard:customer_home")


@admin_required
def admin_home_view(request):
    """Administrator dashboard with live statistics and recent tickets."""
    ticket_stats = Ticket.objects.aggregate(
        total_tickets=Count("id"),
        new_tickets=Count("id", filter=Q(status=Ticket.Status.NEW)),
        open_tickets=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        in_progress_tickets=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        waiting_tickets=Count("id", filter=Q(status=Ticket.Status.WAITING_FOR_USER)),
        fixed_tickets=Count("id", filter=Q(status=Ticket.Status.FIXED)),
        closed_tickets=Count("id", filter=Q(status=Ticket.Status.CLOSED)),
    )
    total_customers = User.objects.filter(role=User.Role.CUSTOMER).count()
    total_applications = Application.objects.count()
    active_applications = Application.objects.filter(is_active=True).count()

    recent_tickets = get_recent_tickets_for_admin(limit=10)
    overview_analytics = build_analytics_payload(days=30)

    return render(
        request,
        "dashboard/admin_home.html",
        {
            "stats": ticket_stats,
            "total_customers": total_customers,
            "total_applications": total_applications,
            "active_applications": active_applications,
            "recent_tickets": recent_tickets,
            "charts_data": overview_analytics["charts"],
        },
    )


@customer_required
def customer_home_view(request):
    """Customer dashboard with ticket summary, recent activity, and filtered tickets."""
    base_qs = Ticket.objects.filter(customer=request.user).select_related("application")
    stats = base_qs.aggregate(
        total_tickets=Count("id"),
        open_tickets=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        in_progress_tickets=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        resolved_tickets=Count(
            "id", filter=Q(status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED])
        ),
    )

    query = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    my_tickets_qs = base_qs
    if query:
        my_tickets_qs = my_tickets_qs.filter(
            Q(ticket_number__icontains=query) | Q(subject__icontains=query)
        )
    if status_filter in Ticket.Status.values:
        my_tickets_qs = my_tickets_qs.filter(status=status_filter)

    recent_tickets = my_tickets_qs.order_by("-updated_at")[:8]
    recent_activity = (
        TicketHistory.objects.filter(ticket__customer=request.user)
        .exclude(action=TicketHistory.Action.INTERNAL_NOTE)
        .select_related("ticket", "actor")
        .order_by("-created_at")[:8]
    )

    return render(
        request,
        "dashboard/customer_home.html",
        {
            "stats": stats,
            "recent_tickets": recent_tickets,
            "recent_activity": recent_activity,
            "query": query,
            "status_filter": status_filter,
            "status_choices": Ticket.Status.choices,
        },
    )


@admin_required
def admin_customer_list(request):
    """Administrator customer directory with search, status filter, and ticket counts."""
    query = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "all").strip().lower()

    customers_qs = (
        User.objects.filter(role=User.Role.CUSTOMER)
        .annotate(ticket_count=Count("tickets"))
        .order_by("-date_joined")
    )

    if query:
        customers_qs = customers_qs.filter(
            Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(company_name__icontains=query)
        )

    if status_filter == "pending":
        customers_qs = customers_qs.filter(is_approved=False, is_active=True)
    elif status_filter == "active":
        customers_qs = customers_qs.filter(is_active=True, is_approved=True)
    elif status_filter == "inactive":
        customers_qs = customers_qs.filter(is_active=False)

    paginator = Paginator(customers_qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    total_customers = User.objects.filter(role=User.Role.CUSTOMER).count()
    pending_customers = User.objects.filter(
        role=User.Role.CUSTOMER, is_approved=False, is_active=True
    ).count()
    active_customers = User.objects.filter(
        role=User.Role.CUSTOMER, is_active=True, is_approved=True
    ).count()

    return render(
        request,
        "dashboard/admin_customer_list.html",
        {
            "page_obj": page_obj,
            "customers": page_obj.object_list,
            "query": query,
            "status_filter": status_filter,
            "total_customers": total_customers,
            "pending_customers": pending_customers,
            "active_customers": active_customers,
            "inactive_customers": User.objects.filter(
                role=User.Role.CUSTOMER, is_active=False
            ).count(),
        },
    )


@admin_required
@require_http_methods(["GET", "POST"])
def admin_customer_create(request):
    """Allow the administrator to create a new customer account."""
    form = AdminCustomerCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        messages.success(
            request,
            f"Customer account for {customer.display_name} ({customer.email}) created.",
        )
        return redirect("dashboard:admin_customer_detail", customer_id=customer.id)

    return render(
        request,
        "dashboard/admin_customer_form.html",
        {"form": form},
    )


@admin_required
def admin_customer_detail(request, customer_id):
    """View customer profile and complete ticket history."""
    customer = get_object_or_404(
        User,
        pk=customer_id,
        role=User.Role.CUSTOMER,
    )
    tickets_qs = (
        Ticket.objects.filter(customer=customer)
        .select_related("application")
        .order_by("-created_at")
    )
    ticket_counts = tickets_qs.aggregate(
        total=Count("id"),
        open_count=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        resolved_count=Count(
            "id", filter=Q(status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED])
        ),
    )

    return render(
        request,
        "dashboard/admin_customer_detail.html",
        {
            "customer": customer,
            "tickets": tickets_qs[:25],
            "ticket_counts": ticket_counts,
        },
    )


@admin_required
@require_http_methods(["POST"])
def admin_customer_approve(request, customer_id):
    """Approve a pending customer registration."""
    customer = get_object_or_404(
        User,
        pk=customer_id,
        role=User.Role.CUSTOMER,
    )
    customer.is_approved = True
    customer.is_active = True
    customer.save(update_fields=["is_approved", "is_active", "updated_at"])
    messages.success(
        request,
        f"Customer '{customer.display_name}' has been approved and can now sign in.",
    )
    if request.POST.get("next") == "detail":
        return redirect("dashboard:admin_customer_detail", customer_id=customer.id)
    return redirect("dashboard:admin_customer_list")


@admin_required
@require_http_methods(["POST"])
def admin_customer_reject(request, customer_id):
    """Reject a pending customer registration (deactivates account to block login/re-signup)."""
    customer = get_object_or_404(
        User,
        pk=customer_id,
        role=User.Role.CUSTOMER,
    )
    customer.is_approved = False
    customer.is_active = False
    customer.save(update_fields=["is_approved", "is_active", "updated_at"])
    messages.warning(
        request,
        f"Registration for '{customer.display_name}' has been rejected.",
    )
    if request.POST.get("next") == "detail":
        return redirect("dashboard:admin_customer_detail", customer_id=customer.id)
    return redirect("dashboard:admin_customer_list")


@admin_required
@require_http_methods(["POST"])
def admin_customer_toggle_active(request, customer_id):
    """Activate or deactivate a customer account via POST."""
    customer = get_object_or_404(
        User,
        pk=customer_id,
        role=User.Role.CUSTOMER,
    )
    customer.is_active = not customer.is_active
    customer.save(update_fields=["is_active", "updated_at"])
    state_label = "activated" if customer.is_active else "deactivated"
    messages.success(
        request,
        f"Customer '{customer.display_name}' has been {state_label}.",
    )
    next_target = request.POST.get("next")
    if next_target == "detail":
        return redirect("dashboard:admin_customer_detail", customer_id=customer.id)
    return redirect("dashboard:admin_customer_list")


@admin_required
@require_http_methods(["GET", "POST"])
def admin_settings_view(request):
    """View and update Support Hub platform settings."""
    settings_obj = PlatformSettings.get_solo()
    form = PlatformSettingsForm(request.POST or None, instance=settings_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Platform settings have been saved.")
        return redirect("dashboard:admin_settings")

    return render(
        request,
        "dashboard/admin_settings.html",
        {"form": form, "settings_obj": settings_obj},
    )


@admin_required
def admin_analytics_view(request):
    """Detailed Chart.js analytics and application/resolution reports."""
    raw_days = (request.GET.get("days") or "30").strip()
    if raw_days == "all":
        days = None
    else:
        try:
            days = int(raw_days)
            if days not in {7, 30, 90, 365}:
                days = 30
                raw_days = "30"
        except ValueError:
            days = 30
            raw_days = "30"

    app_slug = (request.GET.get("application") or "").strip()
    analytics = build_analytics_payload(days=days, app_slug=app_slug)
    applications = Application.objects.all().order_by("name")

    return render(
        request,
        "dashboard/admin_analytics.html",
        {
            "analytics": analytics,
            "charts_data": analytics["charts"],
            "selected_days": raw_days,
            "selected_app": app_slug,
            "applications": applications,
        },
    )


@admin_required
def admin_tickets_export_csv(request):
    """Export filtered tickets to a sanitized CSV file."""
    base_qs = Ticket.objects.select_related("application", "customer")
    filtered_qs, _ = apply_ticket_filters(
        base_qs, request.GET, include_customer_search=True
    )
    return export_tickets_csv_response(filtered_qs)
