"""
Server-side role-based access control decorators and mixins.

Strictly enforces the two-role architecture:
- Administrator (platform owner)
- Customer (external user)
"""

from functools import wraps

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def admin_required(view_func):
    """Restrict view access to authenticated, active administrators."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_active or not request.user.is_admin:
            raise PermissionDenied("Administrator access is required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def customer_required(view_func):
    """Restrict view access to authenticated, active customers."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_active or not request.user.is_customer or not request.user.is_approved:
            raise PermissionDenied("Customer account access is required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Base CBV mixin returning 403 for authenticated users without the required role."""

    permission_denied_message = "You do not have permission to access this page."

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(self.permission_denied_message)
        return super().handle_no_permission()


class AdminRequiredMixin(RoleRequiredMixin):
    """CBV mixin restricting access to the platform administrator."""

    permission_denied_message = "Administrator access is required."

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_active and user.is_admin


class CustomerRequiredMixin(RoleRequiredMixin):
    """CBV mixin restricting access to customer accounts."""

    permission_denied_message = "Customer account access is required."

    def test_func(self):
        user = self.request.user
        return (
            user.is_authenticated
            and user.is_active
            and user.is_customer
            and user.is_approved
        )
