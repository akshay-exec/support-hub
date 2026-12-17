"""Tests for Ticket models, submission, listing, filtering, and ownership isolation."""

import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from applications.models import Application

from .models import Ticket, TicketAttachment, TicketComment, TicketHistory
from .validators import validate_attachment_file

User = get_user_model()


class TicketModelTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="alice@company.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="Smith",
        )
        self.admin = User.objects.create_superuser(
            email="admin@supporthub.local",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="Owner",
        )
        self.app = Application.objects.create(
            name="Excel Automation Tool",
            current_version="1.4.0",
        )

    def test_ticket_number_sequence_and_status_timestamps(self):
        year = timezone.now().year
        t1 = Ticket.objects.create(
            application=self.app,
            customer=self.customer,
            subject="Export crashes on large sheets",
            description="Crashes above 50k rows.",
            category=Ticket.Category.BUG,
            priority=Ticket.Priority.HIGH,
            app_version="1.4.0",
        )
        t2 = Ticket.objects.create(
            application=self.app,
            customer=self.customer,
            subject="Add CSV export option",
            description="Would like UTF-8 CSV export.",
            category=Ticket.Category.FEATURE_REQUEST,
            priority=Ticket.Priority.LOW,
        )
        self.assertEqual(t1.ticket_number, f"SUP-{year}-00001")
        self.assertEqual(t2.ticket_number, f"SUP-{year}-00002")
        self.assertTrue(t1.is_open)
        self.assertFalse(t1.can_reopen)

        t1.status = Ticket.Status.FIXED
        t1.save()
        self.assertIsNotNone(t1.resolved_at)
        self.assertTrue(t1.can_reopen)
        self.assertFalse(t1.is_open)

    def test_comments_attachments_and_history(self):
        ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer,
            subject="Crash on startup",
            description="App exits immediately.",
        )
        comment = TicketComment.objects.create(
            ticket=ticket,
            author=self.admin,
            body="Reproduced locally; investigating.",
            is_internal=True,
        )
        self.assertTrue(comment.is_internal)

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(PRIVATE_STORAGE_ROOT=tmpdir):
                upload = SimpleUploadedFile("error.log", b"Traceback: error", content_type="text/plain")
                attachment = TicketAttachment.objects.create(
                    ticket=ticket,
                    uploaded_by=self.customer,
                    file=upload,
                    original_filename="error.log",
                    file_size=upload.size,
                    content_type="text/plain",
                )
                self.assertIn(ticket.ticket_number, attachment.file.name)

        history = TicketHistory.objects.create(
            ticket=ticket,
            actor=self.customer,
            action=TicketHistory.Action.CREATED,
            description="Ticket submitted.",
        )
        self.assertEqual(history.ticket, ticket)


class TicketSubmissionAndListingTests(TestCase):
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
        self.active_app = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.4.0",
            is_active=True,
        )
        self.inactive_app = Application.objects.create(
            name="Retired App",
            current_version="0.5.0",
            is_active=False,
        )
        self.t1 = Ticket.objects.create(
            application=self.active_app,
            customer=self.customer1,
            subject="JSON validation error",
            description="Fails on multi-item invoice.",
            category=Ticket.Category.ERROR,
            priority=Ticket.Priority.HIGH,
            status=Ticket.Status.NEW,
        )
        self.t2 = Ticket.objects.create(
            application=self.active_app,
            customer=self.customer2,
            subject="Private Bob Ticket",
            description="Only Bob should see this.",
            category=Ticket.Category.BUG,
            priority=Ticket.Priority.CRITICAL,
            status=Ticket.Status.IN_PROGRESS,
        )

    def test_customer_submit_ticket_creates_history_and_defaults_version(self):
        self.client.force_login(self.customer1)
        res = self.client.post(
            reverse("tickets:customer_create"),
            data={
                "application": self.active_app.id,
                "category": Ticket.Category.BUG,
                "priority": Ticket.Priority.MEDIUM,
                "app_version": "",
                "subject": "PDF preview clipped",
                "description": "Right margin gets clipped in print preview.",
                "expected_result": "Full page visible",
                "actual_result": "Right 10mm cut off",
                # Tampered fields that must be ignored server-side
                "customer": self.customer2.id,
                "status": Ticket.Status.CLOSED,
            },
            follow=True,
        )
        created = Ticket.objects.get(subject="PDF preview clipped")
        self.assertRedirects(
            res, reverse("tickets:customer_detail", args=[created.ticket_number])
        )
        self.assertEqual(created.customer, self.customer1)
        self.assertEqual(created.status, Ticket.Status.NEW)
        self.assertEqual(created.app_version, "2.4.0")
        self.assertTrue(
            TicketHistory.objects.filter(
                ticket=created,
                actor=self.customer1,
                action=TicketHistory.Action.CREATED,
            ).exists()
        )

    def test_customer_cannot_submit_ticket_for_inactive_application(self):
        self.client.force_login(self.customer1)
        res = self.client.post(
            reverse("tickets:customer_create"),
            data={
                "application": self.inactive_app.id,
                "category": Ticket.Category.BUG,
                "priority": Ticket.Priority.LOW,
                "subject": "Should fail",
                "description": "Inactive app submission.",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Ticket.objects.filter(subject="Should fail").exists())

    def test_customer_list_and_detail_strictly_scoped_to_owner(self):
        self.client.force_login(self.customer1)

        list_res = self.client.get(reverse("tickets:customer_list"))
        self.assertEqual(list_res.status_code, 200)
        self.assertContains(list_res, self.t1.ticket_number)
        self.assertNotContains(list_res, self.t2.ticket_number)
        self.assertNotContains(list_res, "Private Bob Ticket")

        # Search by ticket number
        search_res = self.client.get(
            reverse("tickets:customer_list"), {"q": self.t1.ticket_number}
        )
        self.assertContains(search_res, self.t1.ticket_number)

        # Direct access to another customer's ticket is denied (404)
        other_res = self.client.get(
            reverse("tickets:customer_detail", args=[self.t2.ticket_number])
        )
        self.assertEqual(other_res.status_code, 404)

    def test_admin_queue_and_role_isolation(self):
        self.client.force_login(self.customer1)
        self.assertEqual(self.client.get(reverse("tickets:admin_list")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("tickets:admin_detail", args=[self.t1.ticket_number])).status_code,
            403,
        )

        self.client.force_login(self.admin)
        admin_res = self.client.get(reverse("tickets:admin_list"))
        self.assertEqual(admin_res.status_code, 200)
        self.assertContains(admin_res, self.t1.ticket_number)
        self.assertContains(admin_res, self.t2.ticket_number)

        filtered = self.client.get(
            reverse("tickets:admin_list"),
            {"customer": str(self.customer2.id), "status": Ticket.Status.IN_PROGRESS},
        )
        self.assertContains(filtered, self.t2.ticket_number)
        self.assertNotContains(filtered, self.t1.ticket_number)


def _make_valid_png_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (8, 8), color="blue")
    img.save(buf, format="PNG")
    return buf.getvalue()


class TicketPhase5Tests(TestCase):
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
            name="Invoice Processing Tool",
            current_version="3.1.0",
            is_active=True,
        )
        self.ticket = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Parser timeout",
            description="Times out on 100-page PDF.",
            priority=Ticket.Priority.MEDIUM,
            status=Ticket.Status.NEW,
        )

    def test_attachment_validator_accepts_valid_and_rejects_spoofed_files(self):
        # Valid files
        validate_attachment_file(
            SimpleUploadedFile("shot.png", _make_valid_png_bytes(), content_type="image/png")
        )
        validate_attachment_file(
            SimpleUploadedFile("doc.pdf", b"%PDF-1.4\n%sample", content_type="application/pdf")
        )
        validate_attachment_file(
            SimpleUploadedFile("trace.log", b"2026-12-17 ERROR failed", content_type="text/plain")
        )
        validate_attachment_file(
            SimpleUploadedFile("clip.mp4", b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00", content_type="video/mp4")
        )

        # Spoofed PNG (executable bytes disguised as .png)
        with self.assertRaises(ValidationError):
            validate_attachment_file(
                SimpleUploadedFile("fake.png", b"MZ\x90\x00fake", content_type="image/png")
            )

        # Spoofed PDF
        with self.assertRaises(ValidationError):
            validate_attachment_file(
                SimpleUploadedFile("fake.pdf", b"<html>alert(1)</html>", content_type="application/pdf")
            )

        # Binary content inside .log
        with self.assertRaises(ValidationError):
            validate_attachment_file(
                SimpleUploadedFile("binary.log", b"abc\x00\x01\x02", content_type="text/plain")
            )

        # Disallowed extension
        with self.assertRaises(ValidationError):
            validate_attachment_file(
                SimpleUploadedFile("script.html", b"<script>alert(1)</script>", content_type="text/html")
            )

    def test_internal_notes_and_attachments_hidden_from_customer(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(PRIVATE_STORAGE_ROOT=tmpdir):
                self.client.force_login(self.admin)
                png = SimpleUploadedFile(
                    "secret_debug.png", _make_valid_png_bytes(), content_type="image/png"
                )
                res = self.client.post(
                    reverse("tickets:admin_detail", args=[self.ticket.ticket_number]),
                    data={
                        "action_type": "reply",
                        "body": "Internal root cause: customer sent malformed XML.",
                        "is_internal": "on",
                        "attachments": [png],
                    },
                    follow=True,
                )
                self.assertEqual(res.status_code, 200)
                internal_att = TicketAttachment.objects.get(original_filename="secret_debug.png")

                # Customer must NOT see internal note, its attachment, or download it
                self.client.force_login(self.customer1)
                cust_res = self.client.get(
                    reverse("tickets:customer_detail", args=[self.ticket.ticket_number])
                )
                self.assertNotContains(cust_res, "malformed XML")
                self.assertNotContains(cust_res, "secret_debug.png")

                dl_res = self.client.get(
                    reverse("tickets:attachment_download", args=[internal_att.id])
                )
                self.assertEqual(dl_res.status_code, 403)

    def test_attachment_download_owner_and_admin_only(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(PRIVATE_STORAGE_ROOT=tmpdir):
                log_file = SimpleUploadedFile(
                    "app.log", b"Error line 1", content_type="text/plain"
                )
                att = TicketAttachment.objects.create(
                    ticket=self.ticket,
                    uploaded_by=self.customer1,
                    file=log_file,
                    original_filename="app.log",
                    file_size=log_file.size,
                    content_type="text/plain",
                )

                # Unauthenticated -> redirect to login
                anon_res = self.client.get(
                    reverse("tickets:attachment_download", args=[att.id])
                )
                self.assertEqual(anon_res.status_code, 302)

                # Other customer -> 403 Forbidden
                self.client.force_login(self.customer2)
                other_res = self.client.get(
                    reverse("tickets:attachment_download", args=[att.id])
                )
                self.assertEqual(other_res.status_code, 403)

                # Ticket owner -> 200 OK with nosniff header
                self.client.force_login(self.customer1)
                owner_res = self.client.get(
                    reverse("tickets:attachment_download", args=[att.id])
                )
                self.assertEqual(owner_res.status_code, 200)
                self.assertEqual(owner_res["X-Content-Type-Options"], "nosniff")
                owner_res.close()

                # Administrator -> 200 OK
                self.client.force_login(self.admin)
                admin_res = self.client.get(
                    reverse("tickets:attachment_download", args=[att.id])
                )
                self.assertEqual(admin_res.status_code, 200)
                admin_res.close()

    def test_admin_status_priority_update_and_customer_reopen(self):
        self.client.force_login(self.admin)
        update_res = self.client.post(
            reverse("tickets:admin_detail", args=[self.ticket.ticket_number]),
            data={
                "action_type": "update_meta",
                "status": Ticket.Status.FIXED,
                "priority": Ticket.Priority.HIGH,
            },
            follow=True,
        )
        self.assertEqual(update_res.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.FIXED)
        self.assertEqual(self.ticket.priority, Ticket.Priority.HIGH)
        self.assertTrue(
            TicketHistory.objects.filter(
                ticket=self.ticket, action=TicketHistory.Action.STATUS_CHANGED
            ).exists()
        )
        self.assertTrue(
            TicketHistory.objects.filter(
                ticket=self.ticket, action=TicketHistory.Action.PRIORITY_CHANGED
            ).exists()
        )

        # Customer reopens the Fixed ticket
        self.client.force_login(self.customer1)
        reopen_res = self.client.post(
            reverse("tickets:customer_reopen", args=[self.ticket.ticket_number]),
            data={"reason": "Issue still occurs with scanned PDFs."},
            follow=True,
        )
        self.assertEqual(reopen_res.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.REOPENED)
        self.assertTrue(
            TicketHistory.objects.filter(
                ticket=self.ticket, action=TicketHistory.Action.REOPENED
            ).exists()
        )

    def test_waiting_for_user_transitions_to_in_progress_on_customer_reply(self):
        self.ticket.status = Ticket.Status.WAITING_FOR_USER
        self.ticket.save()

        self.client.force_login(self.customer1)
        res = self.client.post(
            reverse("tickets:customer_detail", args=[self.ticket.ticket_number]),
            data={"body": "Here are the extra steps you requested."},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.IN_PROGRESS)
        self.assertTrue(
            TicketComment.objects.filter(
                ticket=self.ticket, author=self.customer1, is_internal=False
            ).exists()
        )

    def test_category_date_and_priority_sort_filters(self):
        t_crit = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="Critical feature bug",
            description="Urgent",
            category=Ticket.Category.FEATURE_REQUEST,
            priority=Ticket.Priority.CRITICAL,
        )
        self.client.force_login(self.admin)
        today_str = timezone.now().strftime("%Y-%m-%d")

        res = self.client.get(
            reverse("tickets:admin_list"),
            {
                "category": Ticket.Category.FEATURE_REQUEST,
                "date_from": today_str,
                "date_to": today_str,
                "sort": "highest_priority",
            },
        )
        self.assertEqual(res.status_code, 200)
        tickets = list(res.context["tickets"])
        self.assertEqual(tickets, [t_crit])

        # Verify highest_priority sort puts Critical before Medium
        all_sorted = self.client.get(
            reverse("tickets:admin_list"), {"sort": "highest_priority"}
        )
        sorted_tickets = list(all_sorted.context["tickets"])
        self.assertEqual(sorted_tickets[0], t_crit)
