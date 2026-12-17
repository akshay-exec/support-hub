"""Forms for administrator customer account creation and platform settings."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from accounts.forms import BootstrapFormMixin

from .models import PlatformSettings

User = get_user_model()


class AdminCustomerCreateForm(BootstrapFormMixin, UserCreationForm):
    """Allows the administrator to provision a new Customer account."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    company_name = forms.CharField(max_length=150, required=False)
    phone = forms.CharField(max_length=30, required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "company_name", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = User.Role.CUSTOMER
        user.is_staff = False
        user.is_superuser = False
        user.is_approved = True
        if commit:
            user.save()
        return user


class PlatformSettingsForm(BootstrapFormMixin, forms.ModelForm):
    """Form for managing global Support Hub platform settings."""

    class Meta:
        model = PlatformSettings
        fields = (
            "platform_name",
            "support_email",
            "allow_customer_registration",
            "require_customer_approval",
            "max_attachment_size_mb",
            "email_notifications_enabled",
        )
        widgets = {
            "max_attachment_size_mb": forms.NumberInput(attrs={"min": 1, "max": 200}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_max_attachment_size_mb(self):
        val = self.cleaned_data["max_attachment_size_mb"]
        if val < 1 or val > 200:
            raise forms.ValidationError(
                "Maximum attachment size must be between 1 MB and 200 MB."
            )
        return val
