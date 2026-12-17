"""URL routing for Support Hub REST API (/api/v1/)."""

from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    # Auth & Profile
    path("auth/csrf/", views.csrf_token_view, name="csrf"),
    path("auth/login/", views.api_login, name="login"),
    path("auth/register/", views.api_register, name="register"),
    path("auth/logout/", views.api_logout, name="logout"),
    path("auth/me/", views.api_me, name="me"),
    path("auth/password-change/", views.api_password_change, name="password_change"),
    path("auth/password-reset/", views.api_password_reset, name="password_reset"),
    # Applications
    path("applications/", views.api_customer_applications, name="applications"),
    path("admin/applications/", views.api_admin_applications, name="admin_applications"),
    path(
        "admin/applications/<slug:slug>/",
        views.api_admin_application_detail,
        name="admin_application_detail",
    ),
    path(
        "admin/applications/<slug:slug>/toggle/",
        views.api_admin_application_toggle,
        name="admin_application_toggle",
    ),
    # Customer Tickets
    path("tickets/", views.api_customer_tickets, name="customer_tickets"),
    path(
        "tickets/<str:ticket_number>/",
        views.api_customer_ticket_detail,
        name="customer_ticket_detail",
    ),
    path(
        "tickets/<str:ticket_number>/reply/",
        views.api_customer_ticket_reply,
        name="customer_ticket_reply",
    ),
    path(
        "tickets/<str:ticket_number>/reopen/",
        views.api_customer_ticket_reopen,
        name="customer_ticket_reopen",
    ),
    # Admin Tickets
    path("admin/tickets/", views.api_admin_tickets, name="admin_tickets"),
    path(
        "admin/tickets/<str:ticket_number>/",
        views.api_admin_ticket_detail,
        name="admin_ticket_detail",
    ),
    path(
        "admin/tickets/<str:ticket_number>/reply/",
        views.api_admin_ticket_reply,
        name="admin_ticket_reply",
    ),
    # Dashboards, Analytics, Customers & Settings
    path("dashboard/customer/", views.api_customer_dashboard, name="customer_dashboard"),
    path("dashboard/admin/", views.api_admin_dashboard, name="admin_dashboard"),
    path("admin/analytics/", views.api_admin_analytics, name="admin_analytics"),
    path("admin/customers/", views.api_admin_customers, name="admin_customers"),
    path(
        "admin/customers/<int:customer_id>/",
        views.api_admin_customer_detail,
        name="admin_customer_detail",
    ),
    path(
        "admin/customers/<int:customer_id>/approve/",
        views.api_admin_customer_approve,
        name="admin_customer_approve",
    ),
    path(
        "admin/customers/<int:customer_id>/reject/",
        views.api_admin_customer_reject,
        name="admin_customer_reject",
    ),
    path(
        "admin/customers/<int:customer_id>/toggle/",
        views.api_admin_customer_toggle,
        name="admin_customer_toggle",
    ),
    path("admin/settings/", views.api_admin_settings, name="admin_settings"),
    # Notifications
    path("notifications/", views.api_notifications, name="notifications"),
    path(
        "notifications/<int:notification_id>/read/",
        views.api_notification_mark_read,
        name="notification_mark_read",
    ),
    path(
        "notifications/mark-all-read/",
        views.api_notification_mark_all_read,
        name="notification_mark_all_read",
    ),
]
