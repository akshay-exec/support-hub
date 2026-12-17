"""Serializers for Support Hub REST API (/api/v1/)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.urls import reverse
from django.utils.text import slugify
from rest_framework import serializers

from applications.models import Application
from dashboard.models import PlatformSettings
from notifications.models import Notification
from tickets.models import Ticket, TicketAttachment, TicketComment, TicketHistory

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    ticket_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "display_name",
            "role",
            "role_display",
            "company_name",
            "phone",
            "avatar",
            "is_active",
            "is_approved",
            "email_notifications_enabled",
            "date_joined",
            "ticket_count",
        )
        read_only_fields = (
            "id",
            "email",
            "role",
            "is_active",
            "is_approved",
            "date_joined",
        )


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    company_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(value)
        return value


class ApplicationSerializer(serializers.ModelSerializer):
    ticket_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Application
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "current_version",
            "logo",
            "release_info",
            "is_active",
            "ticket_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}

    def validate_slug(self, value):
        raw = (value or "").strip()
        if not raw:
            return ""
        normalized = slugify(raw)
        if not normalized:
            raise serializers.ValidationError("Slug must contain letters, numbers, or hyphens.")
        qs = Application.objects.filter(slug=normalized)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("An application with this slug already exists.")
        return normalized


class TicketAttachmentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    preview_url = serializers.SerializerMethodField()
    is_image = serializers.SerializerMethodField()

    class Meta:
        model = TicketAttachment
        fields = (
            "id",
            "original_filename",
            "file_size",
            "content_type",
            "is_image",
            "download_url",
            "preview_url",
            "created_at",
        )

    def get_download_url(self, obj):
        return reverse("tickets:attachment_download", args=[obj.id])

    def get_preview_url(self, obj):
        if obj.content_type in {"image/png", "image/jpeg"}:
            return f"{reverse('tickets:attachment_download', args=[obj.id])}?inline=1"
        return None

    def get_is_image(self, obj):
        return obj.content_type in {"image/png", "image/jpeg"}


class TicketCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.display_name", read_only=True)
    author_is_admin = serializers.BooleanField(source="author.is_admin", read_only=True)
    attachments = TicketAttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = TicketComment
        fields = (
            "id",
            "author_name",
            "author_is_admin",
            "body",
            "is_internal",
            "attachments",
            "created_at",
        )


class TicketHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    action_display = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = TicketHistory
        fields = (
            "id",
            "actor_name",
            "action",
            "action_display",
            "field_name",
            "old_value",
            "new_value",
            "description",
            "created_at",
        )

    def get_actor_name(self, obj):
        return obj.actor.display_name if obj.actor else "System"


class TicketSummarySerializer(serializers.ModelSerializer):
    application_name = serializers.CharField(source="application.name", read_only=True)
    application_slug = serializers.CharField(source="application.slug", read_only=True)
    customer_name = serializers.CharField(source="customer.display_name", read_only=True)
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    priority_display = serializers.CharField(source="get_priority_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    is_open = serializers.BooleanField(read_only=True)
    can_reopen = serializers.BooleanField(read_only=True)
    needs_admin_attention = serializers.SerializerMethodField()
    attention_reason = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = (
            "id",
            "ticket_number",
            "application",
            "application_name",
            "application_slug",
            "customer",
            "customer_name",
            "customer_email",
            "subject",
            "category",
            "category_display",
            "priority",
            "priority_display",
            "status",
            "status_display",
            "app_version",
            "is_open",
            "can_reopen",
            "needs_admin_attention",
            "attention_reason",
            "created_at",
            "updated_at",
            "resolved_at",
            "closed_at",
        )

    def _resolve_attention_reason(self, obj):
        if obj.status == Ticket.Status.NEW:
            return "new"
        if obj.status == Ticket.Status.REOPENED:
            return "reopened"
        if getattr(obj, "latest_actor_role", None) == "customer":
            return "customer_activity"
        return None

    def get_needs_admin_attention(self, obj):
        return self._resolve_attention_reason(obj) is not None

    def get_attention_reason(self, obj):
        return self._resolve_attention_reason(obj)


class TicketDetailSerializer(TicketSummarySerializer):
    customer_company = serializers.CharField(source="customer.company_name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta(TicketSummarySerializer.Meta):
        fields = TicketSummarySerializer.Meta.fields + (
            "description",
            "expected_result",
            "actual_result",
            "customer_company",
            "customer_phone",
        )


class TicketCreateSerializer(serializers.ModelSerializer):
    application = serializers.PrimaryKeyRelatedField(
        queryset=Application.objects.filter(is_active=True)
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


class NotificationSerializer(serializers.ModelSerializer):
    ticket_number = serializers.CharField(
        source="ticket.ticket_number", read_only=True, allow_null=True
    )
    event_type_display = serializers.CharField(source="get_event_type_display", read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id",
            "ticket_number",
            "event_type",
            "event_type_display",
            "title",
            "message",
            "is_read",
            "email_sent",
            "created_at",
        )


class PlatformSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        fields = (
            "platform_name",
            "support_email",
            "allow_customer_registration",
            "require_customer_approval",
            "max_attachment_size_mb",
            "email_notifications_enabled",
            "updated_at",
        )
        read_only_fields = ("updated_at",)

    def validate_max_attachment_size_mb(self, value):
        if value < 1 or value > 200:
            raise serializers.ValidationError(
                "Maximum attachment size must be between 1 and 200 MB."
            )
        return value
