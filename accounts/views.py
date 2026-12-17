"""
Authentication, registration, password management, and profile views.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from dashboard.models import PlatformSettings

from .forms import (
    CustomerRegistrationForm,
    EmailLoginForm,
    ProfileUpdateForm,
    StyledPasswordChangeForm,
)
from .security import (
    is_login_rate_limited,
    record_failed_login,
    reset_login_attempts,
)


@require_http_methods(["GET", "POST"])
def login_view(request):
    """Authenticate user by email with rate-limiting protection."""
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    form = EmailLoginForm(request.POST or None)
    status_code = 200

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        password = form.cleaned_data["password"]
        remember_me = form.cleaned_data["remember_me"]

        if is_login_rate_limited(request, email):
            form.add_error(
                None,
                "Too many failed login attempts. Please wait 15 minutes before trying again.",
            )
            status_code = 429
        else:
            user = authenticate(request, username=email, password=password)
            if user is not None and user.is_active:
                reset_login_attempts(request, email)
                if user.is_customer and not user.is_approved:
                    form.add_error(
                        None,
                        "Your account is pending administrator approval. "
                        "You will be able to sign in once the administrator approves your registration.",
                    )
                else:
                    login(request, user)
                    if not remember_me:
                        request.session.set_expiry(0)

                    if next_url and url_has_allowed_host_and_scheme(
                        url=next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        return redirect(next_url)
                    return redirect("dashboard:home")
            else:
                record_failed_login(request, email)
                form.add_error(None, "Invalid email address or password.")

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": next_url},
        status=status_code,
    )


@require_http_methods(["GET", "POST"])
def register_view(request):
    """Public customer self-registration (strictly Customer role)."""
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    settings_obj = PlatformSettings.get_solo()
    if not settings_obj.allow_customer_registration:
        return render(
            request,
            "accounts/registration_closed.html",
            status=403,
        )

    form = CustomerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.is_approved = not settings_obj.require_customer_approval
        user.save()

        if not user.is_approved:
            return render(
                request,
                "accounts/registration_pending.html",
                {"pending_email": user.email},
            )

        login(request, user)
        messages.success(
            request,
            f"Welcome to Support Hub, {user.first_name}! Your customer account is ready.",
        )
        return redirect("dashboard:home")

    return render(request, "accounts/register.html", {"form": form})


@require_http_methods(["POST"])
def logout_view(request):
    """Sign out the current user via POST request."""
    if request.user.is_authenticated:
        logout(request)
        messages.info(request, "You have been signed out.")
    return redirect("accounts:login")


@login_required
@require_http_methods(["GET", "POST"])
def profile_view(request):
    """Manage profile details and password for the signed-in user."""
    base_template = (
        "layouts/admin_base.html"
        if request.user.is_admin
        else "layouts/customer_base.html"
    )
    profile_form = ProfileUpdateForm(
        request.POST if request.POST.get("form_type") == "profile" else None,
        request.FILES if request.POST.get("form_type") == "profile" else None,
        instance=request.user,
    )
    password_form = StyledPasswordChangeForm(
        user=request.user,
        data=request.POST if request.POST.get("form_type") == "password" else None,
    )

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "profile" and profile_form.is_valid():
            profile_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
        if form_type == "password" and password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password has been changed successfully.")
            return redirect("accounts:profile")

    return render(
        request,
        "accounts/profile.html",
        {
            "base_template": base_template,
            "profile_form": profile_form,
            "password_form": password_form,
        },
    )
