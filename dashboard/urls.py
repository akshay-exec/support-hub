"""URL routes for administrator/customer dashboards, customer management, and settings."""

from django.urls import path

from .views import (
    admin_analytics_view,
    admin_customer_approve,
    admin_customer_create,
    admin_customer_detail,
    admin_customer_list,
    admin_customer_reject,
    admin_customer_toggle_active,
    admin_home_view,
    admin_settings_view,
    admin_tickets_export_csv,
    customer_home_view,
    home_dispatch_view,
)

app_name = "dashboard"

urlpatterns = [
    path("", home_dispatch_view, name="home"),
    path("admin/", admin_home_view, name="admin_home"),
    path("customer/", customer_home_view, name="customer_home"),
    # Administrator customer management
    path("admin/customers/", admin_customer_list, name="admin_customer_list"),
    path("admin/customers/new/", admin_customer_create, name="admin_customer_create"),
    path(
        "admin/customers/<int:customer_id>/",
        admin_customer_detail,
        name="admin_customer_detail",
    ),
    path(
        "admin/customers/<int:customer_id>/approve/",
        admin_customer_approve,
        name="admin_customer_approve",
    ),
    path(
        "admin/customers/<int:customer_id>/reject/",
        admin_customer_reject,
        name="admin_customer_reject",
    ),
    path(
        "admin/customers/<int:customer_id>/toggle/",
        admin_customer_toggle_active,
        name="admin_customer_toggle_active",
    ),
    # Administrator analytics & reports
    path("admin/analytics/", admin_analytics_view, name="admin_analytics"),
    path("admin/tickets/export.csv", admin_tickets_export_csv, name="admin_tickets_export_csv"),
    # Administrator platform settings
    path("admin/settings/", admin_settings_view, name="admin_settings"),
]
