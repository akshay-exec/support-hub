"""Forms for ticket submission, replies, internal notes, attachments, and metadata updates."""

from django import forms

from accounts.forms import BootstrapFormMixin
from applications.models import Application

from .models import Ticket, TicketComment
from .validators import MultipleFileField


class TicketCreateForm(BootstrapFormMixin, forms.ModelForm):
    """Customer ticket submission form (active applications + validated attachments)."""

    attachments = MultipleFileField(
        required=False,
        label="Attachments (optional)",
        help_text="Screenshots (PNG/JPG), PDFs, log/text files, or MP4 recordings.",
    )

    class Meta:
        model = Ticket
        fields = (
            "application",
            "category",
            "priority",
            "app_version",
            "subject",
            "description",
            "expected_result",
            "actual_result",
        )
        widgets = {
            "app_version": forms.TextInput(
                attrs={"placeholder": "e.g., 2.4.0 (auto-filled from app if blank)"}
            ),
            "subject": forms.TextInput(
                attrs={"placeholder": "Brief summary of the issue or request"}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Describe what happened, steps to reproduce, and any error messages...",
                }
            ),
            "expected_result": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Optional: What did you expect to happen?",
                }
            ),
            "actual_result": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Optional: What actually happened?",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["application"].queryset = Application.objects.filter(
            is_active=True
        ).order_by("name")
        self.fields["application"].empty_label = "Select an application..."
        self._apply_bootstrap_classes()


class TicketReplyForm(BootstrapFormMixin, forms.Form):
    """Form for posting public replies (customers/admin) or internal notes (admin only)."""

    body = forms.CharField(
        label="Message",
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Write your reply...",
            }
        ),
    )
    attachments = MultipleFileField(
        required=False,
        label="Attach files (optional)",
    )
    is_internal = forms.BooleanField(
        required=False,
        label="Private internal note (only visible to administrator)",
    )

    def __init__(self, *args, allow_internal: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.allow_internal = allow_internal
        if not allow_internal:
            self.fields.pop("is_internal", None)
        else:
            self.fields["body"].widget.attrs["placeholder"] = (
                "Write a public reply to the customer or check internal note below..."
            )
        self._apply_bootstrap_classes()

    def clean_body(self):
        body = (self.cleaned_data.get("body") or "").strip()
        if not body:
            raise forms.ValidationError("Message cannot be empty.")
        return body


class TicketMetaUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Administrator form for updating ticket status and priority."""

    class Meta:
        model = Ticket
        fields = ("status", "priority")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
