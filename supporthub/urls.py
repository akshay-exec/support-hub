"""Root URL configuration for Support Hub."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from .views import healthcheck_view

urlpatterns = [
    path("healthz/", healthcheck_view, name="healthcheck"),
    path("api/v1/", include("api.urls")),
    path("django-admin/", admin.site.urls),
    path("", RedirectView.as_view(pattern_name="dashboard:home", permanent=False), name="root"),
    path("accounts/", include("accounts.urls")),
    path("applications/", include("applications.urls")),
    path("tickets/", include("tickets.urls")),
    path("notifications/", include("notifications.urls")),
    path("dashboard/", include("dashboard.urls")),
]

# Serve public media (application logos, user avatars) in development only.
# Private ticket attachments are NEVER served through MEDIA_URL; they use
# authenticated, permission-checked views in the tickets app.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
