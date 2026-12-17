"""Django admin configuration for PlatformSettings model."""

from django.contrib import admin

from .models import PlatformSettings


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "platform_name",
        "support_email",
        "allow_customer_registration",
        "max_attachment_size_mb",
        "email_notifications_enabled",
        "updated_at",
    )
