"""
Platform configuration models for the Support Hub administrator dashboard.
"""

from django.db import models


class PlatformSettings(models.Model):
    """Singleton-style configuration managed by the platform administrator."""

    platform_name = models.CharField(max_length=100, default="Support Hub")
    support_email = models.EmailField(default="support@supporthub.local")
    allow_customer_registration = models.BooleanField(default=True)
    require_customer_approval = models.BooleanField(
        default=True,
        help_text="Require administrator approval before newly registered customers can sign in.",
    )
    max_attachment_size_mb = models.PositiveSmallIntegerField(default=25)
    email_notifications_enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "platform settings"
        verbose_name_plural = "platform settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return f"{self.platform_name} Settings"
