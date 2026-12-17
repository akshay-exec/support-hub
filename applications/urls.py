"""URL configuration for administrator and customer application views."""

from django.urls import path

from .views import (
    admin_application_create,
    admin_application_edit,
    admin_application_list,
    admin_application_toggle_active,
    customer_application_detail,
    customer_application_list,
)

app_name = "applications"

urlpatterns = [
    # Administrator management routes
    path("manage/", admin_application_list, name="admin_list"),
    path("manage/new/", admin_application_create, name="admin_create"),
    path("manage/<slug:slug>/edit/", admin_application_edit, name="admin_edit"),
    path(
        "manage/<slug:slug>/toggle/",
        admin_application_toggle_active,
        name="admin_toggle_active",
    ),
    # Customer catalog routes (active applications only)
    path("", customer_application_list, name="customer_list"),
    path("<slug:slug>/", customer_application_detail, name="customer_detail"),
]
