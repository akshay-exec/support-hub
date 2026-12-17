"""Forms for administrator software application management."""

import os

from django import forms
from django.utils.text import slugify

from accounts.forms import BootstrapFormMixin

from .models import Application


class ApplicationForm(BootstrapFormMixin, forms.ModelForm):
    """Create and edit form for supported software applications."""

    MAX_LOGO_BYTES = 2 * 1024 * 1024
    ALLOWED_LOGO_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

    class Meta:
        model = Application
        fields = (
            "name",
            "slug",
            "current_version",
            "description",
            "release_info",
            "logo",
            "is_active",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g., E-Way Bill Generator"}),
            "slug": forms.TextInput(
                attrs={"placeholder": "Leave blank to auto-generate from name"}
            ),
            "current_version": forms.TextInput(attrs={"placeholder": "e.g., 1.0.0"}),
            "description": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Brief overview of what this application does..."}
            ),
            "release_info": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Optional latest release notes or changelog..."}
            ),
            "logo": forms.ClearableFileInput(attrs={"accept": ".png,.jpg,.jpeg,.webp"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self._apply_bootstrap_classes()

    def clean_slug(self):
        raw_slug = (self.cleaned_data.get("slug") or "").strip()
        if not raw_slug:
            return ""
        normalized = slugify(raw_slug)
        if not normalized:
            raise forms.ValidationError("Slug must contain letters, numbers, or hyphens.")
        qs = Application.objects.filter(slug=normalized)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("An application with this slug already exists.")
        return normalized

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and hasattr(logo, "size"):
            if logo.size > self.MAX_LOGO_BYTES:
                raise forms.ValidationError("Application logo must be 2 MB or smaller.")
            _, ext = os.path.splitext(logo.name)
            if ext.lower() not in self.ALLOWED_LOGO_EXTS:
                raise forms.ValidationError(
                    "Allowed logo formats: PNG, JPG, JPEG, or WEBP."
                )
        return logo
