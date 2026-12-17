"""
Forms for customer registration, login, profile management, and password flows.
"""

import os

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

from dashboard.models import PlatformSettings

User = get_user_model()


class BootstrapFormMixin:
    """Applies consistent Bootstrap 5 classes to form widgets."""

    def _apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"form-check-input {existing}".strip()
            elif isinstance(widget, forms.Select):
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"form-select {existing}".strip()
            else:
                existing = widget.attrs.get("class", "")
                widget.attrs["class"] = f"form-control {existing}".strip()


class CustomerRegistrationForm(BootstrapFormMixin, UserCreationForm):
    """Public registration form strictly creating Customer accounts."""

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Jane", "autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Doe", "autocomplete": "family-name"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={"placeholder": "you@company.com", "autocomplete": "email"}
        ),
    )
    company_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(
            attrs={"placeholder": "Optional company or organization name"}
        ),
    )
    phone = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Optional phone number"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "company_name", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {"placeholder": "Minimum 8 characters", "autocomplete": "new-password"}
        )
        self.fields["password2"].widget.attrs.update(
            {"placeholder": "Re-enter password", "autocomplete": "new-password"}
        )
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        # Explicitly enforce non-privileged Customer role on registration
        user.role = User.Role.CUSTOMER
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class EmailLoginForm(BootstrapFormMixin, forms.Form):
    """Email + password login form."""

    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={"placeholder": "you@company.com", "autocomplete": "email", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"placeholder": "Enter your password", "autocomplete": "current-password"}
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        label="Keep me signed in",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Allows authenticated users to update safe profile fields only."""

    MAX_AVATAR_BYTES = 2 * 1024 * 1024
    ALLOWED_AVATAR_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "company_name",
            "phone",
            "avatar",
            "email_notifications_enabled",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "company_name": forms.TextInput(attrs={"placeholder": "Company or organization"}),
            "phone": forms.TextInput(attrs={"placeholder": "+1 555 0100"}),
            "avatar": forms.ClearableFileInput(attrs={"accept": ".png,.jpg,.jpeg,.webp"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        if self.instance and self.instance.pk and self.instance.is_admin:
            self.fields["require_customer_approval"] = forms.BooleanField(
                required=False,
                initial=PlatformSettings.get_solo().require_customer_approval,
                label="Require administrator approval for new customer registrations",
            )
        self._apply_bootstrap_classes()

    def save(self, commit=True):
        user = super().save(commit=commit)
        if (
            commit
            and user.is_admin
            and "require_customer_approval" in self.cleaned_data
        ):
            settings_obj = PlatformSettings.get_solo()
            settings_obj.require_customer_approval = self.cleaned_data[
                "require_customer_approval"
            ]
            settings_obj.save(
                update_fields=["require_customer_approval", "updated_at"]
            )
        return user

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar and hasattr(avatar, "size"):
            if avatar.size > self.MAX_AVATAR_BYTES:
                raise forms.ValidationError("Avatar image must be 2 MB or smaller.")
            _, ext = os.path.splitext(avatar.name)
            if ext.lower() not in self.ALLOWED_AVATAR_EXTS:
                raise forms.ValidationError(
                    "Allowed avatar formats: PNG, JPG, JPEG, or WEBP."
                )
        return avatar


class StyledPasswordResetForm(BootstrapFormMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update({"placeholder": "you@company.com"})
        self._apply_bootstrap_classes()


class StyledSetPasswordForm(BootstrapFormMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
