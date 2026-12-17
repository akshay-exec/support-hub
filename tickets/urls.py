"""URL configuration for customer and administrator ticket views."""

from django.urls import path

from .views import (
    admin_ticket_detail,
    admin_ticket_list,
    attachment_download,
    customer_ticket_create,
    customer_ticket_detail,
    customer_ticket_list,
    customer_ticket_reopen,
)

app_name = "tickets"

urlpatterns = [
    # Customer ticket routes
    path("", customer_ticket_list, name="customer_list"),
    path("new/", customer_ticket_create, name="customer_create"),
    path("view/<str:ticket_number>/", customer_ticket_detail, name="customer_detail"),
    path(
        "view/<str:ticket_number>/reopen/",
        customer_ticket_reopen,
        name="customer_reopen",
    ),
    # Administrator ticket queue routes
    path("manage/", admin_ticket_list, name="admin_list"),
    path("manage/<str:ticket_number>/", admin_ticket_detail, name="admin_detail"),
    # Secure attachment download (owner + admin only)
    path("attachments/<int:attachment_id>/download/", attachment_download, name="attachment_download"),
]
