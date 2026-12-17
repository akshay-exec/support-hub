"""Tests for in-app notifications, SMTP email delivery, triggers, and inbox isolation."""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from applications.models import Application
from dashboard.models import PlatformSettings
from tickets.models import Ticket

from .models import Notification

User = get_user_model()


class NotificationModelTests(TestCase):
    def test_create_notification(self):
        customer = User.objects.create_user(
            email="bob@example.com",
            password="StrongPassword123!",
            first_name="Bob",
            last_name="Jones",
        )
        app = Application.objects.create(name="Invoice Processing Tool")
        ticket = Ticket.objects.create(
            application=app,
            customer=customer,
            subject="PDF parser issue",
            description="Fails on scanned PDFs.",
        )
        notif = Notification.objects.create(
            recipient=customer,
            ticket=ticket,
            event_type=Notification.EventType.TICKET_FIXED,
            title=f"{ticket.ticket_number} marked as Fixed",
            message="Please verify the fix in v1.0.1.",
        )
        self.assertFalse(notif.is_read)
        self.assertEqual(notif.ticket, ticket)


class NotificationWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="owner@supporthub.local",
            password="OwnerPassword123!",
            first_name="Site",
            last_name="Owner",
        )
        self.customer1 = User.objects.create_user(
            email="alice@example.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="One",
        )
        self.customer2 = User.objects.create_user(
            email="bob@example.com",
            password="StrongPassword123!",
            first_name="Bob",
            last_name="Two",
        )
        self.app = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.4.0",
            is_active=True,
        )

    def test_new_ticket_notifies_admin_in_app_and_email(self):
        mail.outbox.clear()
        self.client.force_login(self.customer1)
        self.client.post(
            reverse("tickets:customer_create"),
            data={
                "application": self.app.id,
                "category": Ticket.Category.BUG,
                "priority": Ticket.Priority.HIGH,
                "subject": "JSON error on save",
                "description": "Throws KeyError.",
            },
        )
        notif = Notification.objects.get(
            recipient=self.admin, event_type=Notification.EventType.NEW_TICKET
        )
        self.assertTrue(notif.email_sent)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.admin.email])

    def test_admin_public_reply_notifies_customer_while_internal_note_does_not(self):
        ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Sync issue",
            description="Timeout on sync.",
        )
        self.client.force_login(self.admin)

        # Internal note -> ZERO customer notifications/emails
        mail.outbox.clear()
        self.client.post(
            reverse("tickets:admin_detail", args=[ticket.ticket_number]),
            data={
                "action_type": "reply",
                "body": "Internal note: check server logs.",
                "is_internal": "on",
            },
        )
        self.assertEqual(Notification.objects.filter(recipient=self.customer1).count(), 0)
        self.assertEqual(len(mail.outbox), 0)

        # Public reply -> notifies customer in-app and via email
        self.client.post(
            reverse("tickets:admin_detail", args=[ticket.ticket_number]),
            data={
                "action_type": "reply",
                "body": "Could you share your invoice XML?",
            },
        )
        notif = Notification.objects.get(
            recipient=self.customer1, event_type=Notification.EventType.ADMIN_REPLIED
        )
        self.assertTrue(notif.email_sent)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.customer1.email])

    def test_status_change_events_for_info_requested_fixed_and_closed(self):
        ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Export bug",
            description="Blank PDF.",
        )
        self.client.force_login(self.admin)

        for status_val, expected_event in [
            (Ticket.Status.WAITING_FOR_USER, Notification.EventType.INFO_REQUESTED),
            (Ticket.Status.FIXED, Notification.EventType.TICKET_FIXED),
            (Ticket.Status.CLOSED, Notification.EventType.TICKET_CLOSED),
        ]:
            mail.outbox.clear()
            self.client.post(
                reverse("tickets:admin_detail", args=[ticket.ticket_number]),
                data={
                    "action_type": "update_meta",
                    "status": status_val,
                    "priority": ticket.priority,
                },
            )
            self.assertTrue(
                Notification.objects.filter(
                    recipient=self.customer1,
                    ticket=ticket,
                    event_type=expected_event,
                ).exists()
            )
            self.assertEqual(len(mail.outbox), 1)

    def test_email_preferences_suppress_smtp_while_keeping_in_app_notification(self):
        self.customer1.email_notifications_enabled = False
        self.customer1.save(update_fields=["email_notifications_enabled"])

        ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Pref test",
            description="Desc",
        )
        mail.outbox.clear()
        self.client.force_login(self.admin)
        self.client.post(
            reverse("tickets:admin_detail", args=[ticket.ticket_number]),
            data={"action_type": "reply", "body": "Public reply"},
        )
        notif = Notification.objects.get(recipient=self.customer1)
        self.assertFalse(notif.email_sent)
        self.assertEqual(len(mail.outbox), 0)

        # Also test global PlatformSettings toggle
        self.customer1.email_notifications_enabled = True
        self.customer1.save(update_fields=["email_notifications_enabled"])
        ps = PlatformSettings.get_solo()
        ps.email_notifications_enabled = False
        ps.save()

        self.client.post(
            reverse("tickets:admin_detail", args=[ticket.ticket_number]),
            data={
                "action_type": "update_meta",
                "status": Ticket.Status.FIXED,
                "priority": ticket.priority,
            },
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_notification_inbox_open_and_isolation(self):
        ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Inbox test",
            description="Desc",
        )
        notif1 = Notification.objects.create(
            recipient=self.customer1,
            ticket=ticket,
            event_type=Notification.EventType.ADMIN_REPLIED,
            title="Admin replied",
            message="Please review.",
        )

        # Other customer cannot view/open/mark-read notif1
        self.client.force_login(self.customer2)
        self.assertEqual(
            self.client.get(reverse("notifications:open", args=[notif1.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("notifications:mark_read", args=[notif1.id])).status_code,
            404,
        )

        # Owner opens notification -> marked read and redirected to customer ticket detail
        self.client.force_login(self.customer1)
        open_res = self.client.get(reverse("notifications:open", args=[notif1.id]))
        self.assertRedirects(
            open_res, reverse("tickets:customer_detail", args=[ticket.ticket_number])
        )
        notif1.refresh_from_db()
        self.assertTrue(notif1.is_read)
