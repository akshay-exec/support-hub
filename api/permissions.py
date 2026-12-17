"""DRF permission classes enforcing two-role and approval-aware access control."""

from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Allow access strictly to active platform administrators."""

    message = "Administrator access is required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_admin)


class IsApprovedCustomer(BasePermission):
    """Allow access strictly to active, administrator-approved customers."""

    message = "Approved customer account access is required."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_customer
            and user.is_approved
        )


class IsApprovedActiveUser(BasePermission):
    """Allow access to active admins or approved customers."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        return bool(user.is_admin or user.is_approved)
