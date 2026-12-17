"""Tests for Support Hub REST API (/api/v1/)."""

import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from applications.models import Application
from dashboard.models import PlatformSettings
from notifications.models import Notification
from tickets.models import Ticket

User = get_user_model()


def _png_file(name="shot.png"):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color="blue").save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


class SupportHubApiTests(APITestCase):
    def setUp(self):
        cache.clear()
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
        self.app_active = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.4.0",
            is_active=True,
        )
        self.app_inactive = Application.objects.create(
            name="Legacy Tool",
            current_version="0.9.0",
            is_active=False,
        )

    def test_csrf_and_registration_approval_flow(self):
        csrf_res = self.client.get(reverse("api:csrf"))
        self.assertEqual(csrf_res.status_code, 200)
        self.assertIn("csrfToken", csrf_res.json())

        reg_res = self.client.post(
            reverse("api:register"),
            data={
                "first_name": "Pending",
                "last_name": "User",
                "email": "pending@example.com",
                "password": "ComplexPassword999!",
                "role": "admin",  # Must be ignored
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, 201)
        self.assertTrue(reg_res.json()["pending_approval"])
        new_user = User.objects.get(email="pending@example.com")
        self.assertEqual(new_user.role, User.Role.CUSTOMER)
        self.assertFalse(new_user.is_approved)

        # Unapproved customer blocked at login with 403 pending_approval
        login_res = self.client.post(
            reverse("api:login"),
            data={"email": "pending@example.com", "password": "ComplexPassword999!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 403)
        self.assertEqual(login_res.json()["code"], "pending_approval")

        # Admin approves customer via API
        self.client.force_authenticate(user=self.admin)
        app_res = self.client.post(
            reverse("api:admin_customer_approve", args=[new_user.id])
        )
        self.assertEqual(app_res.status_code, 200)
        new_user.refresh_from_db()
        self.assertTrue(new_user.is_approved)

    def test_customer_cannot_access_admin_endpoints_or_toggle_approval(self):
        self.client.force_authenticate(user=self.customer1)
        for name in (
            "api:admin_dashboard",
            "api:admin_analytics",
            "api:admin_tickets",
            "api:admin_applications",
            "api:admin_customers",
            "api:admin_settings",
        ):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

        # Customer PATCH to /auth/me/ cannot alter require_customer_approval
        self.client.patch(
            reverse("api:me"),
            data={"first_name": "Alicia", "require_customer_approval": False},
            format="json",
        )
        self.assertTrue(PlatformSettings.get_solo().require_customer_approval)

        # Admin PATCH to /auth/me/ CAN toggle require_customer_approval
        self.client.force_authenticate(user=self.admin)
        me_res = self.client.patch(
            reverse("api:me"),
            data={"require_customer_approval": False},
            format="json",
        )
        self.assertEqual(me_res.status_code, 200)
        self.assertFalse(PlatformSettings.get_solo().require_customer_approval)

    def test_applications_visibility_and_admin_crud(self):
        self.client.force_authenticate(user=self.customer1)
        cust_apps = self.client.get(reverse("api:applications")).json()
        self.assertEqual(len(cust_apps), 1)
        self.assertEqual(cust_apps[0]["slug"], self.app_active.slug)

        self.client.force_authenticate(user=self.admin)
        create_res = self.client.post(
            reverse("api:admin_applications"),
            data={"name": "Invoice Tool", "current_version": "1.0.0"},
            format="json",
        )
        self.assertEqual(create_res.status_code, 201)
        slug = create_res.json()["slug"]

        toggle_res = self.client.post(
            reverse("api:admin_application_toggle", args=[slug])
        )
        self.assertEqual(toggle_res.status_code, 200)
        self.assertFalse(toggle_res.json()["is_active"])

    def test_ticket_lifecycle_attachments_internal_notes_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(PRIVATE_STORAGE_ROOT=tmpdir):
                self.client.force_authenticate(user=self.customer1)
                create_res = self.client.post(
                    reverse("api:customer_tickets"),
                    data={
                        "application": self.app_active.id,
                        "category": Ticket.Category.BUG,
                        "priority": Ticket.Priority.HIGH,
                        "subject": "API crash",
                        "description": "Crashes with attachment",
                        "attachments": [_png_file("bug.png")],
                    },
                    format="multipart",
                )
                self.assertEqual(create_res.status_code, 201)
                ticket_number = create_res.json()["ticket_number"]

                # Other customer gets 404
                self.client.force_authenticate(user=self.customer2)
                self.assertEqual(
                    self.client.get(
                        reverse("api:customer_ticket_detail", args=[ticket_number])
                    ).status_code,
                    404,
                )

                # Admin adds internal note and marks Fixed
                self.client.force_authenticate(user=self.admin)
                self.client.post(
                    reverse("api:admin_ticket_reply", args=[ticket_number]),
                    data={"body": "Secret internal note", "is_internal": True},
                    format="json",
                )
                self.client.patch(
                    reverse("api:admin_ticket_detail", args=[ticket_number]),
                    data={"status": Ticket.Status.FIXED, "priority": Ticket.Priority.CRITICAL},
                    format="json",
                )

                # Customer detail must exclude internal notes
                self.client.force_authenticate(user=self.customer1)
                detail_res = self.client.get(
                    reverse("api:customer_ticket_detail", args=[ticket_number])
                )
                self.assertEqual(detail_res.status_code, 200)
                detail_json = detail_res.json()
                self.assertEqual(len(detail_json["comments"]), 0)
                self.assertEqual(len(detail_json["attachments"]), 1)
                self.assertTrue(detail_json["ticket"]["can_reopen"])

                # Customer reopens Fixed ticket
                reopen_res = self.client.post(
                    reverse("api:customer_ticket_reopen", args=[ticket_number]),
                    data={"reason": "Still happening"},
                    format="json",
                )
                self.assertEqual(reopen_res.status_code, 200)
                self.assertEqual(reopen_res.json()["status"], Ticket.Status.REOPENED)

                # Customer notifications include TICKET_FIXED
                notif_res = self.client.get(reverse("api:notifications")).json()
                self.assertGreaterEqual(notif_res["count"], 1)
                notif_id = notif_res["results"][0]["id"]
                self.client.post(reverse("api:notification_mark_read", args=[notif_id]))
                self.assertTrue(Notification.objects.get(pk=notif_id).is_read)

    def test_admin_dashboard_prioritizes_new_tickets_on_top(self):
        older_new = Ticket.objects.create(
            application=self.app_active,
            customer=self.customer1,
            subject="Older new ticket",
            description="New status",
            status=Ticket.Status.NEW,
        )
        newer_in_progress = Ticket.objects.create(
            application=self.app_active,
            customer=self.customer1,
            subject="Newer in-progress ticket",
            description="Already in progress",
            status=Ticket.Status.IN_PROGRESS,
        )
        self.client.force_authenticate(user=self.admin)
        res = self.client.get(reverse("api:admin_dashboard"))
        self.assertEqual(res.status_code, 200)
        recent = res.json()["recent_tickets"]
        self.assertEqual(recent[0]["ticket_number"], older_new.ticket_number)
        self.assertEqual(recent[1]["ticket_number"], newer_in_progress.ticket_number)
        self.assertTrue(recent[0]["needs_admin_attention"])
        self.assertEqual(recent[0]["attention_reason"], "new")
        self.assertFalse(recent[1]["needs_admin_attention"])

    def test_admin_highlights_reopened_and_customer_replied_tickets(self):
        reopened_ticket = Ticket.objects.create(
            application=self.app_active,
            customer=self.customer1,
            subject="Reopened issue",
            description="Customer reopened",
            status=Ticket.Status.REOPENED,
        )
        replied_ticket = Ticket.objects.create(
            application=self.app_active,
            customer=self.customer1,
            subject="Active reply issue",
            description="Customer replied while in progress",
            status=Ticket.Status.IN_PROGRESS,
        )
        calm_ticket = Ticket.objects.create(
            application=self.app_active,
            customer=self.customer1,
            subject="Calm fixed issue",
            description="Handled by admin",
            status=Ticket.Status.FIXED,
        )

        # Customer replies to replied_ticket via API
        self.client.force_authenticate(user=self.customer1)
        reply_res = self.client.post(
            reverse("api:customer_ticket_reply", args=[replied_ticket.ticket_number]),
            {"body": "Here are extra logs."},
            format="json",
        )
        self.assertEqual(reply_res.status_code, 201)

        self.client.force_authenticate(user=self.admin)
        dash_res = self.client.get(reverse("api:admin_dashboard"))
        self.assertEqual(dash_res.status_code, 200)
        dash_data = dash_res.json()
        self.assertEqual(dash_data["stats"]["reopened_tickets"], 1)

        by_num = {t["ticket_number"]: t for t in dash_data["recent_tickets"]}
        self.assertTrue(by_num[reopened_ticket.ticket_number]["needs_admin_attention"])
        self.assertEqual(by_num[reopened_ticket.ticket_number]["attention_reason"], "reopened")
        self.assertTrue(by_num[replied_ticket.ticket_number]["needs_admin_attention"])
        self.assertEqual(
            by_num[replied_ticket.ticket_number]["attention_reason"], "customer_activity"
        )
        self.assertFalse(by_num[calm_ticket.ticket_number]["needs_admin_attention"])
        # Calm ticket (not needing attention) must sort after both highlighted tickets
        recent_nums = [t["ticket_number"] for t in dash_data["recent_tickets"]]
        self.assertGreater(
            recent_nums.index(calm_ticket.ticket_number),
            recent_nums.index(reopened_ticket.ticket_number),
        )
        self.assertGreater(
            recent_nums.index(calm_ticket.ticket_number),
            recent_nums.index(replied_ticket.ticket_number),
        )

        # All Tickets endpoint also exposes attention flags; admin reply clears customer_activity
        tickets_res = self.client.get(reverse("api:admin_tickets"))
        self.assertEqual(tickets_res.status_code, 200)
        all_by_num = {t["ticket_number"]: t for t in tickets_res.json()["results"]}
        self.assertEqual(
            all_by_num[replied_ticket.ticket_number]["attention_reason"], "customer_activity"
        )

        self.client.post(
            reverse("api:admin_ticket_reply", args=[replied_ticket.ticket_number]),
            {"body": "Thanks, reviewing now."},
            format="json",
        )
        tickets_after = self.client.get(reverse("api:admin_tickets")).json()["results"]
        after_by_num = {t["ticket_number"]: t for t in tickets_after}
        self.assertFalse(after_by_num[replied_ticket.ticket_number]["needs_admin_attention"])
