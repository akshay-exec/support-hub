"""Context processors for Support Hub templates."""

from django.contrib.auth import get_user_model
from django.db.utils import OperationalError, ProgrammingError

from notifications.models import Notification

from .models import PlatformSettings

User = get_user_model()


def platform_settings_context(request):
    """Provide singleton PlatformSettings, pending customer count, and unread notifications count."""
    try:
        pending_count = 0
        unread_notifications = 0
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            unread_notifications = Notification.objects.filter(
                recipient=user,
                is_read=False,
            ).count()
            if user.is_admin:
                pending_count = User.objects.filter(
                    role=User.Role.CUSTOMER,
                    is_approved=False,
                    is_active=True,
                ).count()
        return {
            "platform_settings": PlatformSettings.get_solo(),
            "pending_customers_count": pending_count,
            "unread_notifications_count": unread_notifications,
        }
    except (OperationalError, ProgrammingError):
        return {
            "platform_settings": None,
            "pending_customers_count": 0,
            "unread_notifications_count": 0,
        }
