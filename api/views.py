"""REST API views powering the Next.js Support Hub frontend."""

from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.security import (
    is_login_rate_limited,
    record_failed_login,
    reset_login_attempts,
)
from applications.models import Application
from dashboard.analytics import (
    annotate_ticket_attention,
    build_analytics_payload,
    get_recent_tickets_for_admin,
)
from dashboard.models import PlatformSettings
from notifications.models import Notification
from notifications.services import (
    notify_admin_reply,
    notify_customer_reply,
    notify_new_ticket,
    notify_status_change,
)
from tickets.models import Ticket, TicketComment, TicketHistory
from tickets.validators import get_max_attachment_bytes, validate_attachment_file
from tickets.views import _save_attachments, apply_ticket_filters

from .permissions import IsAdminRole, IsApprovedActiveUser, IsApprovedCustomer
from .serializers import (
    ApplicationSerializer,
    NotificationSerializer,
    PlatformSettingsSerializer,
    RegisterSerializer,
    TicketAttachmentSerializer,
    TicketCommentSerializer,
    TicketCreateSerializer,
    TicketDetailSerializer,
    TicketHistorySerializer,
    TicketSummarySerializer,
    UserSerializer,
)

User = get_user_model()


def _paginate(queryset, request, serializer_cls, page_size: int = 20):
    paginator = PageNumberPagination()
    paginator.page_size = page_size
    page = paginator.paginate_queryset(queryset, request)
    serializer = serializer_cls(page, many=True, context={"request": request})
    return paginator.get_paginated_response(serializer.data)


def _validate_uploaded_files(request):
    files = request.FILES.getlist("attachments")
    for f in files:
        validate_attachment_file(f)
    return files


# ---------------------------------------------------------------------------
# Auth & Profile Endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_token_view(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["POST"])
@permission_classes([AllowAny])
def api_login(request):
    email = (request.data.get("email") or "").strip().lower()
    password = request.data.get("password") or ""
    remember_me = bool(request.data.get("remember_me", True))

    if not email or not password:
        return Response(
            {"detail": "Email and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if is_login_rate_limited(request, email):
        return Response(
            {"detail": "Too many failed login attempts. Please wait 15 minutes before trying again."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = authenticate(request, username=email, password=password)
    if user is not None and user.is_active:
        reset_login_attempts(request, email)
        if user.is_customer and not user.is_approved:
            return Response(
                {
                    "code": "pending_approval",
                    "detail": (
                        "Your account is pending administrator approval. "
                        "You will be able to sign in once approved."
                    ),
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        login(request, user)
        if not remember_me:
            request.session.set_expiry(0)
        return Response({"user": UserSerializer(user).data})

    record_failed_login(request, email)
    return Response(
        {"detail": "Invalid email address or password."},
        status=status.HTTP_401_UNAUTHORIZED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def api_register(request):
    settings_obj = PlatformSettings.get_solo()
    if not settings_obj.allow_customer_registration:
        return Response(
            {"detail": "Customer registration is currently disabled by the administrator."},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    user = User.objects.create_user(
        email=data["email"],
        password=data["password"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        company_name=data.get("company_name", ""),
        phone=data.get("phone", ""),
        is_approved=not settings_obj.require_customer_approval,
    )

    if user.is_approved:
        login(request, user)
        return Response(
            {"pending_approval": False, "user": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )

    return Response(
        {
            "pending_approval": True,
            "detail": "Account created and waiting for administrator approval.",
            "user": UserSerializer(user).data,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_logout(request):
    logout(request)
    return Response({"detail": "Signed out."})


@api_view(["GET", "PATCH"])
@permission_classes([IsApprovedActiveUser])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_me(request):
    settings_obj = PlatformSettings.get_solo()
    if request.method == "PATCH":
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        if request.user.is_admin and "require_customer_approval" in request.data:
            raw_val = request.data.get("require_customer_approval")
            if isinstance(raw_val, bool):
                settings_obj.require_customer_approval = raw_val
            else:
                settings_obj.require_customer_approval = str(raw_val).lower() in {
                    "1",
                    "true",
                    "yes",
                    "on",
                }
            settings_obj.save(update_fields=["require_customer_approval", "updated_at"])

    unread_count = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).count()
    pending_customers_count = (
        User.objects.filter(
            role=User.Role.CUSTOMER, is_approved=False, is_active=True
        ).count()
        if request.user.is_admin
        else 0
    )

    return Response(
        {
            "user": UserSerializer(request.user).data,
            "unread_notifications_count": unread_count,
            "pending_customers_count": pending_customers_count,
            "platform": {
                "platform_name": settings_obj.platform_name,
                "max_attachment_size_mb": settings_obj.max_attachment_size_mb,
                "require_customer_approval": (
                    settings_obj.require_customer_approval
                    if request.user.is_admin
                    else None
                ),
            },
        }
    )


@api_view(["POST"])
@permission_classes([IsApprovedActiveUser])
def api_password_change(request):
    form = PasswordChangeForm(request.user, data=request.data)
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return Response({"detail": "Password updated successfully."})
    return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def api_password_reset(request):
    form = PasswordResetForm(data=request.data)
    if form.is_valid():
        form.save(
            request=request,
            use_https=request.is_secure(),
            email_template_name="accounts/emails/password_reset_email.txt",
            subject_template_name="accounts/emails/password_reset_subject.txt",
        )
        return Response(
            {
                "detail": (
                    "If an account exists for that email address, "
                    "password reset instructions have been sent."
                )
            }
        )
    return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------------------------
# Applications Endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsApprovedActiveUser])
def api_customer_applications(request):
    qs = Application.objects.filter(is_active=True).order_by("name")
    q = (request.query_params.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    return Response(ApplicationSerializer(qs, many=True).data)


@api_view(["GET", "POST"])
@permission_classes([IsAdminRole])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_admin_applications(request):
    if request.method == "POST":
        serializer = ApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        app = serializer.save()
        return Response(ApplicationSerializer(app).data, status=status.HTTP_201_CREATED)

    qs = Application.objects.annotate(ticket_count=Count("tickets")).order_by("name")
    q = (request.query_params.get("q") or "").strip()
    status_filter = (request.query_params.get("status") or "all").strip().lower()
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(slug__icontains=q)
            | Q(description__icontains=q)
            | Q(current_version__icontains=q)
        )
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    return Response(ApplicationSerializer(qs, many=True).data)


@api_view(["GET", "PATCH"])
@permission_classes([IsAdminRole])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_admin_application_detail(request, slug):
    app = get_object_or_404(Application, slug=slug)
    if request.method == "PATCH":
        serializer = ApplicationSerializer(app, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        app = serializer.save()
    return Response(ApplicationSerializer(app).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def api_admin_application_toggle(request, slug):
    app = get_object_or_404(Application, slug=slug)
    app.is_active = not app.is_active
    app.save(update_fields=["is_active", "updated_at"])
    return Response(ApplicationSerializer(app).data)


# ---------------------------------------------------------------------------
# Customer Ticket Endpoints
# ---------------------------------------------------------------------------


@api_view(["GET", "POST"])
@permission_classes([IsApprovedCustomer])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_customer_tickets(request):
    if request.method == "POST":
        serializer = TicketCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            uploaded_files = _validate_uploaded_files(request)
        except DjangoValidationError as exc:
            return Response(
                {"attachments": exc.messages}, status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            ticket = serializer.save(
                customer=request.user,
                status=Ticket.Status.NEW,
                app_version=(
                    serializer.validated_data.get("app_version", "").strip()
                    or serializer.validated_data["application"].current_version
                ),
            )
            TicketHistory.objects.create(
                ticket=ticket,
                actor=request.user,
                action=TicketHistory.Action.CREATED,
                new_value=ticket.get_status_display(),
                description=f"Ticket {ticket.ticket_number} submitted for {ticket.application.name}.",
            )
            if uploaded_files:
                _save_attachments(ticket, request.user, uploaded_files)

        notify_new_ticket(ticket)
        return Response(
            TicketDetailSerializer(ticket).data, status=status.HTTP_201_CREATED
        )

    base_qs = Ticket.objects.filter(customer=request.user).select_related(
        "application", "customer"
    )
    filtered_qs, _ = apply_ticket_filters(base_qs, request.query_params)
    return _paginate(filtered_qs, request, TicketSummarySerializer, page_size=15)


@api_view(["GET"])
@permission_classes([IsApprovedCustomer])
def api_customer_ticket_detail(request, ticket_number):
    ticket = get_object_or_404(
        Ticket.objects.select_related("application", "customer"),
        ticket_number=ticket_number,
        customer=request.user,
    )
    comments = (
        ticket.comments.filter(is_internal=False)
        .select_related("author")
        .prefetch_related("attachments")
        .order_by("created_at")
    )
    attachments = (
        ticket.attachments.filter(
            Q(comment__isnull=True) | Q(comment__is_internal=False)
        )
        .order_by("created_at")
    )
    history = ticket.history.exclude(
        action=TicketHistory.Action.INTERNAL_NOTE
    ).select_related("actor")

    return Response(
        {
            "ticket": TicketDetailSerializer(ticket).data,
            "comments": TicketCommentSerializer(comments, many=True).data,
            "attachments": TicketAttachmentSerializer(attachments, many=True).data,
            "history": TicketHistorySerializer(history, many=True).data,
            "max_attachment_mb": get_max_attachment_bytes() // (1024 * 1024),
        }
    )


@api_view(["POST"])
@permission_classes([IsApprovedCustomer])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_customer_ticket_reply(request, ticket_number):
    ticket = get_object_or_404(
        Ticket, ticket_number=ticket_number, customer=request.user
    )
    if not ticket.is_open:
        return Response(
            {"detail": "Replies are disabled while this ticket is closed or resolved. Reopen it first."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    body = (request.data.get("body") or "").strip()
    if not body:
        return Response(
            {"body": ["Message cannot be empty."]},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        uploaded_files = _validate_uploaded_files(request)
    except DjangoValidationError as exc:
        return Response(
            {"attachments": exc.messages}, status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        comment = TicketComment.objects.create(
            ticket=ticket,
            author=request.user,
            body=body,
            is_internal=False,
        )
        TicketHistory.objects.create(
            ticket=ticket,
            actor=request.user,
            action=TicketHistory.Action.CUSTOMER_REPLIED,
            description="Customer posted a reply.",
        )
        if uploaded_files:
            _save_attachments(ticket, request.user, uploaded_files, comment=comment)

        if ticket.status == Ticket.Status.WAITING_FOR_USER:
            old_status = ticket.get_status_display()
            ticket.status = Ticket.Status.IN_PROGRESS
            ticket.save()
            TicketHistory.objects.create(
                ticket=ticket,
                actor=request.user,
                action=TicketHistory.Action.STATUS_CHANGED,
                field_name="status",
                old_value=old_status,
                new_value=ticket.get_status_display(),
                description="Status moved to In Progress after customer reply.",
            )
        else:
            ticket.save(update_fields=["updated_at"])

    notify_customer_reply(ticket, comment)
    return Response(TicketCommentSerializer(comment).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsApprovedCustomer])
def api_customer_ticket_reopen(request, ticket_number):
    ticket = get_object_or_404(
        Ticket, ticket_number=ticket_number, customer=request.user
    )
    if not ticket.can_reopen:
        return Response(
            {"detail": "Only Fixed or Closed tickets can be reopened."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    reason = (request.data.get("reason") or "").strip()
    with transaction.atomic():
        old_status = ticket.get_status_display()
        ticket.status = Ticket.Status.REOPENED
        ticket.save()
        if reason:
            TicketComment.objects.create(
                ticket=ticket,
                author=request.user,
                body=f"Reopened ticket: {reason}",
                is_internal=False,
            )
        TicketHistory.objects.create(
            ticket=ticket,
            actor=request.user,
            action=TicketHistory.Action.REOPENED,
            field_name="status",
            old_value=old_status,
            new_value=ticket.get_status_display(),
            description=reason or "Ticket reopened by customer.",
        )

    notify_status_change(ticket, old_status, ticket.status, actor=request.user)
    return Response(TicketDetailSerializer(ticket).data)


# ---------------------------------------------------------------------------
# Administrator Ticket Endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsAdminRole])
def api_admin_tickets(request):
    base_qs = annotate_ticket_attention(
        Ticket.objects.select_related("application", "customer")
    )
    filtered_qs, _ = apply_ticket_filters(
        base_qs, request.query_params, include_customer_search=True
    )
    return _paginate(filtered_qs, request, TicketSummarySerializer, page_size=20)


@api_view(["GET", "PATCH"])
@permission_classes([IsAdminRole])
def api_admin_ticket_detail(request, ticket_number):
    ticket = get_object_or_404(
        Ticket.objects.select_related("application", "customer"),
        ticket_number=ticket_number,
    )

    if request.method == "PATCH":
        old_status = ticket.status
        old_status_label = ticket.get_status_display()
        old_priority = ticket.priority
        old_priority_label = ticket.get_priority_display()

        new_status = request.data.get("status", ticket.status)
        new_priority = request.data.get("priority", ticket.priority)

        if new_status not in Ticket.Status.values:
            return Response({"status": ["Invalid status."]}, status=status.HTTP_400_BAD_REQUEST)
        if new_priority not in Ticket.Priority.values:
            return Response({"priority": ["Invalid priority."]}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            ticket.status = new_status
            ticket.priority = new_priority
            ticket.save()

            if ticket.status != old_status:
                hist_action = (
                    TicketHistory.Action.CLOSED
                    if ticket.status == Ticket.Status.CLOSED
                    else TicketHistory.Action.STATUS_CHANGED
                )
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action=hist_action,
                    field_name="status",
                    old_value=old_status_label,
                    new_value=ticket.get_status_display(),
                    description=(
                        f"Status changed from {old_status_label} to "
                        f"{ticket.get_status_display()}."
                    ),
                )

            if ticket.priority != old_priority:
                TicketHistory.objects.create(
                    ticket=ticket,
                    actor=request.user,
                    action=TicketHistory.Action.PRIORITY_CHANGED,
                    field_name="priority",
                    old_value=old_priority_label,
                    new_value=ticket.get_priority_display(),
                    description=(
                        f"Priority changed from {old_priority_label} to "
                        f"{ticket.get_priority_display()}."
                    ),
                )

        if ticket.status != old_status:
            notify_status_change(ticket, old_status_label, ticket.status, actor=request.user)

    comments = (
        ticket.comments.select_related("author")
        .prefetch_related("attachments")
        .order_by("created_at")
    )
    attachments = ticket.attachments.order_by("created_at")
    history = ticket.history.select_related("actor")

    return Response(
        {
            "ticket": TicketDetailSerializer(ticket).data,
            "comments": TicketCommentSerializer(comments, many=True).data,
            "attachments": TicketAttachmentSerializer(attachments, many=True).data,
            "history": TicketHistorySerializer(history, many=True).data,
            "max_attachment_mb": get_max_attachment_bytes() // (1024 * 1024),
        }
    )


@api_view(["POST"])
@permission_classes([IsAdminRole])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def api_admin_ticket_reply(request, ticket_number):
    ticket = get_object_or_404(Ticket, ticket_number=ticket_number)
    body = (request.data.get("body") or "").strip()
    if not body:
        return Response({"body": ["Message cannot be empty."]}, status=status.HTTP_400_BAD_REQUEST)

    raw_internal = request.data.get("is_internal", False)
    is_internal = (
        raw_internal
        if isinstance(raw_internal, bool)
        else str(raw_internal).lower() in {"1", "true", "yes", "on"}
    )

    try:
        uploaded_files = _validate_uploaded_files(request)
    except DjangoValidationError as exc:
        return Response({"attachments": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        comment = TicketComment.objects.create(
            ticket=ticket,
            author=request.user,
            body=body,
            is_internal=is_internal,
        )
        TicketHistory.objects.create(
            ticket=ticket,
            actor=request.user,
            action=(
                TicketHistory.Action.INTERNAL_NOTE
                if is_internal
                else TicketHistory.Action.ADMIN_REPLIED
            ),
            description=(
                "Administrator added a private internal note."
                if is_internal
                else "Administrator posted a public reply."
            ),
        )
        if uploaded_files:
            _save_attachments(
                ticket,
                request.user,
                uploaded_files,
                comment=comment,
                log_history=not is_internal,
            )
        ticket.save(update_fields=["updated_at"])

    notify_admin_reply(ticket, comment)
    return Response(TicketCommentSerializer(comment).data, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Dashboard, Analytics, Customer Management & Platform Settings
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsApprovedCustomer])
def api_customer_dashboard(request):
    base_qs = Ticket.objects.filter(customer=request.user).select_related(
        "application", "customer"
    )
    stats = base_qs.aggregate(
        total_tickets=Count("id"),
        open_tickets=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        in_progress_tickets=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        resolved_tickets=Count(
            "id", filter=Q(status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED])
        ),
    )
    recent_tickets = base_qs.order_by("-updated_at")[:8]
    recent_activity = (
        TicketHistory.objects.filter(ticket__customer=request.user)
        .exclude(action=TicketHistory.Action.INTERNAL_NOTE)
        .select_related("ticket", "actor")
        .order_by("-created_at")[:8]
    )
    return Response(
        {
            "stats": stats,
            "recent_tickets": TicketSummarySerializer(recent_tickets, many=True).data,
            "recent_activity": [
                {
                    "id": item.id,
                    "ticket_number": item.ticket.ticket_number,
                    "action_display": item.get_action_display(),
                    "description": item.description,
                    "created_at": item.created_at,
                }
                for item in recent_activity
            ],
        }
    )


@api_view(["GET"])
@permission_classes([IsAdminRole])
def api_admin_dashboard(request):
    stats = Ticket.objects.aggregate(
        total_tickets=Count("id"),
        new_tickets=Count("id", filter=Q(status=Ticket.Status.NEW)),
        reopened_tickets=Count("id", filter=Q(status=Ticket.Status.REOPENED)),
        open_tickets=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        in_progress_tickets=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        waiting_tickets=Count("id", filter=Q(status=Ticket.Status.WAITING_FOR_USER)),
        fixed_tickets=Count("id", filter=Q(status=Ticket.Status.FIXED)),
        closed_tickets=Count("id", filter=Q(status=Ticket.Status.CLOSED)),
    )
    total_customers = User.objects.filter(role=User.Role.CUSTOMER).count()
    pending_customers = User.objects.filter(
        role=User.Role.CUSTOMER, is_approved=False, is_active=True
    ).count()
    total_applications = Application.objects.count()
    active_applications = Application.objects.filter(is_active=True).count()
    recent_tickets = get_recent_tickets_for_admin(limit=10)
    analytics = build_analytics_payload(days=30)

    return Response(
        {
            "stats": {
                **stats,
                "total_customers": total_customers,
                "pending_customers": pending_customers,
                "total_applications": total_applications,
                "active_applications": active_applications,
            },
            "recent_tickets": TicketSummarySerializer(recent_tickets, many=True).data,
            "charts": analytics["charts"],
        }
    )


@api_view(["GET"])
@permission_classes([IsAdminRole])
def api_admin_analytics(request):
    raw_days = (request.query_params.get("days") or "30").strip()
    if raw_days == "all":
        days = None
    else:
        try:
            days = int(raw_days)
            if days not in {7, 30, 90, 365}:
                days = 30
        except ValueError:
            days = 30
    app_slug = (request.query_params.get("application") or "").strip()
    return Response(build_analytics_payload(days=days, app_slug=app_slug))


@api_view(["GET", "POST"])
@permission_classes([IsAdminRole])
def api_admin_customers(request):
    if request.method == "POST":
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        customer = User.objects.create_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            company_name=data.get("company_name", ""),
            phone=data.get("phone", ""),
            is_approved=True,
        )
        return Response(UserSerializer(customer).data, status=status.HTTP_201_CREATED)

    qs = (
        User.objects.filter(role=User.Role.CUSTOMER)
        .annotate(ticket_count=Count("tickets"))
        .order_by("-date_joined")
    )
    q = (request.query_params.get("q") or "").strip()
    status_filter = (request.query_params.get("status") or "all").strip().lower()
    if q:
        qs = qs.filter(
            Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(company_name__icontains=q)
        )
    if status_filter == "pending":
        qs = qs.filter(is_approved=False, is_active=True)
    elif status_filter == "active":
        qs = qs.filter(is_active=True, is_approved=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    return _paginate(qs, request, UserSerializer, page_size=20)


@api_view(["GET"])
@permission_classes([IsAdminRole])
def api_admin_customer_detail(request, customer_id):
    customer = get_object_or_404(User, pk=customer_id, role=User.Role.CUSTOMER)
    tickets_qs = (
        Ticket.objects.filter(customer=customer)
        .select_related("application", "customer")
        .order_by("-created_at")
    )
    counts = tickets_qs.aggregate(
        total=Count("id"),
        open_count=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        resolved_count=Count(
            "id", filter=Q(status__in=[Ticket.Status.FIXED, Ticket.Status.CLOSED])
        ),
    )
    return Response(
        {
            "customer": UserSerializer(customer).data,
            "ticket_counts": counts,
            "tickets": TicketSummarySerializer(tickets_qs[:25], many=True).data,
        }
    )


@api_view(["POST"])
@permission_classes([IsAdminRole])
def api_admin_customer_approve(request, customer_id):
    customer = get_object_or_404(User, pk=customer_id, role=User.Role.CUSTOMER)
    customer.is_approved = True
    customer.is_active = True
    customer.save(update_fields=["is_approved", "is_active", "updated_at"])
    return Response(UserSerializer(customer).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def api_admin_customer_reject(request, customer_id):
    customer = get_object_or_404(User, pk=customer_id, role=User.Role.CUSTOMER)
    customer.is_approved = False
    customer.is_active = False
    customer.save(update_fields=["is_approved", "is_active", "updated_at"])
    return Response(UserSerializer(customer).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def api_admin_customer_toggle(request, customer_id):
    customer = get_object_or_404(User, pk=customer_id, role=User.Role.CUSTOMER)
    customer.is_active = not customer.is_active
    customer.save(update_fields=["is_active", "updated_at"])
    return Response(UserSerializer(customer).data)


@api_view(["GET", "PATCH"])
@permission_classes([IsAdminRole])
def api_admin_settings(request):
    settings_obj = PlatformSettings.get_solo()
    if request.method == "PATCH":
        serializer = PlatformSettingsSerializer(
            settings_obj, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        settings_obj = serializer.save()
    return Response(PlatformSettingsSerializer(settings_obj).data)


# ---------------------------------------------------------------------------
# Notifications Endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsApprovedActiveUser])
def api_notifications(request):
    filter_mode = (request.query_params.get("filter") or "all").strip().lower()
    qs = Notification.objects.filter(recipient=request.user).select_related("ticket")
    if filter_mode == "unread":
        qs = qs.filter(is_read=False)
    return _paginate(qs, request, NotificationSerializer, page_size=20)


@api_view(["POST"])
@permission_classes([IsApprovedActiveUser])
def api_notification_mark_read(request, notification_id):
    notif = get_object_or_404(
        Notification, pk=notification_id, recipient=request.user
    )
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=["is_read"])
    return Response(NotificationSerializer(notif).data)


@api_view(["POST"])
@permission_classes([IsApprovedActiveUser])
def api_notification_mark_all_read(request):
    updated = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).update(is_read=True)
    return Response({"marked_read": updated})
