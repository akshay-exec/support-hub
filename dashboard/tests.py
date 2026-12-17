"""Tests for dashboards, customer management, platform settings, and role isolation."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from applications.models import Application
from tickets.models import Ticket, TicketHistory

from .models import PlatformSettings

User = get_user_model()


class PlatformSettingsTests(TestCase):
    def test_get_solo_returns_single_instance(self):
        s1 = PlatformSettings.get_solo()
        s2 = PlatformSettings.get_solo()
        self.assertEqual(s1.pk, 1)
        self.assertEqual(s1.pk, s2.pk)
        self.assertEqual(PlatformSettings.objects.count(), 1)


class DashboardRoleAccessTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="Customer",
        )
        self.admin = User.objects.create_superuser(
            email="owner@supporthub.local",
            password="OwnerPassword123!",
            first_name="Site",
            last_name="Owner",
        )

    def test_anonymous_users_redirect_to_login(self):
        for name in (
            "dashboard:home",
            "dashboard:admin_home",
            "dashboard:customer_home",
            "dashboard:admin_customer_list",
            "dashboard:admin_settings",
        ):
            res = self.client.get(reverse(name))
            self.assertEqual(res.status_code, 302)
            self.assertIn(reverse("accounts:login"), res["Location"])

    def test_customer_cannot_access_admin_routes(self):
        self.client.force_login(self.customer)
        for url in (
            reverse("dashboard:admin_home"),
            reverse("dashboard:admin_customer_list"),
            reverse("dashboard:admin_customer_create"),
            reverse("dashboard:admin_customer_detail", args=[self.customer.id]),
            reverse("dashboard:admin_settings"),
        ):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_cannot_access_customer_dashboard(self):
        self.client.force_login(self.admin)
        res = self.client.get(reverse("dashboard:customer_home"))
        self.assertEqual(res.status_code, 403)


class DashboardPhase6FunctionalTests(TestCase):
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
            company_name="Acme Ltd",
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
        self.t_new = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="New issue",
            description="Desc",
            status=Ticket.Status.NEW,
        )
        self.t_prog = Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="In progress issue",
            description="Desc",
            status=Ticket.Status.IN_PROGRESS,
        )
        self.t_fixed = Ticket.objects.create(
            application=self.app,
            customer=self.customer2,
            subject="Fixed issue",
            description="Desc",
            status=Ticket.Status.FIXED,
        )
        TicketHistory.objects.create(
            ticket=self.t_new,
            actor=self.customer1,
            action=TicketHistory.Action.CREATED,
            description="Ticket created.",
        )
        TicketHistory.objects.create(
            ticket=self.t_new,
            actor=self.admin,
            action=TicketHistory.Action.INTERNAL_NOTE,
            description="Secret admin diagnostic note",
        )

    def test_admin_dashboard_statistics(self):
        self.client.force_login(self.admin)
        res = self.client.get(reverse("dashboard:admin_home"))
        self.assertEqual(res.status_code, 200)
        stats = res.context["stats"]
        self.assertEqual(stats["total_tickets"], 3)
        self.assertEqual(stats["new_tickets"], 1)
        self.assertEqual(stats["open_tickets"], 2)
        self.assertEqual(stats["in_progress_tickets"], 1)
        self.assertEqual(stats["fixed_tickets"], 1)
        self.assertEqual(res.context["total_customers"], 2)
        self.assertEqual(res.context["total_applications"], 1)

    def test_customer_dashboard_stats_and_internal_history_excluded(self):
        self.client.force_login(self.customer1)
        res = self.client.get(reverse("dashboard:customer_home"))
        self.assertEqual(res.status_code, 200)
        stats = res.context["stats"]
        self.assertEqual(stats["total_tickets"], 2)
        self.assertEqual(stats["open_tickets"], 2)
        self.assertEqual(stats["in_progress_tickets"], 1)
        self.assertEqual(stats["resolved_tickets"], 0)
        self.assertNotContains(res, "Secret admin diagnostic note")
        self.assertNotContains(res, self.t_fixed.ticket_number)

    def test_admin_customer_management_crud_and_toggle(self):
        self.client.force_login(self.admin)

        list_res = self.client.get(reverse("dashboard:admin_customer_list"), {"q": "Acme"})
        self.assertContains(list_res, "alice@example.com")
        self.assertNotContains(list_res, "bob@example.com")

        create_res = self.client.post(
            reverse("dashboard:admin_customer_create"),
            data={
                "first_name": "Charlie",
                "last_name": "Three",
                "email": "charlie@example.com",
                "company_name": "Delta Inc",
                "phone": "555-1234",
                "password1": "CharlieStrong999!",
                "password2": "CharlieStrong999!",
            },
            follow=True,
        )
        self.assertEqual(create_res.status_code, 200)
        charlie = User.objects.get(email="charlie@example.com")
        self.assertEqual(charlie.role, User.Role.CUSTOMER)
        self.assertFalse(charlie.is_staff)

        toggle_res = self.client.post(
            reverse("dashboard:admin_customer_toggle_active", args=[charlie.id]),
            follow=True,
        )
        self.assertEqual(toggle_res.status_code, 200)
        charlie.refresh_from_db()
        self.assertFalse(charlie.is_active)

    def test_admin_platform_settings_update(self):
        self.client.force_login(self.admin)
        res = self.client.post(
            reverse("dashboard:admin_settings"),
            data={
                "platform_name": "Acme Support Hub",
                "support_email": "help@acme.example",
                "max_attachment_size_mb": 50,
                "allow_customer_registration": "",
                "email_notifications_enabled": "on",
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        updated = PlatformSettings.get_solo()
        self.assertEqual(updated.platform_name, "Acme Support Hub")
        self.assertEqual(updated.max_attachment_size_mb, 50)
        self.assertFalse(updated.allow_customer_registration)
        self.assertFalse(updated.require_customer_approval)

    def test_admin_can_approve_and_reject_pending_customers(self):
        pending_user = User.objects.create_user(
            email="pending1@example.com",
            password="PendingPassword123!",
            first_name="Pending",
            last_name="One",
            is_approved=False,
        )
        pending_user2 = User.objects.create_user(
            email="pending2@example.com",
            password="PendingPassword123!",
            first_name="Pending",
            last_name="Two",
            is_approved=False,
        )

        # Customer cannot approve or reject
        self.client.force_login(self.customer1)
        self.assertEqual(
            self.client.post(
                reverse("dashboard:admin_customer_approve", args=[pending_user.id])
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("dashboard:admin_customer_reject", args=[pending_user2.id])
            ).status_code,
            403,
        )

        # Admin sees pending list and approves pending_user, rejects pending_user2
        self.client.force_login(self.admin)
        pending_list = self.client.get(
            reverse("dashboard:admin_customer_list"), {"status": "pending"}
        )
        self.assertContains(pending_list, "pending1@example.com")
        self.assertNotContains(pending_list, "alice@example.com")

        self.client.post(
            reverse("dashboard:admin_customer_approve", args=[pending_user.id])
        )
        pending_user.refresh_from_db()
        self.assertTrue(pending_user.is_approved)
        self.assertTrue(pending_user.is_active)

        self.client.post(
            reverse("dashboard:admin_customer_reject", args=[pending_user2.id])
        )
        pending_user2.refresh_from_db()
        self.assertFalse(pending_user2.is_approved)
        self.assertFalse(pending_user2.is_active)

        # Approved customer can now sign in
        self.client.post(reverse("accounts:logout"))
        login_res = self.client.post(
            reverse("accounts:login"),
            data={"email": "pending1@example.com", "password": "PendingPassword123!"},
            follow=True,
        )
        self.assertRedirects(login_res, reverse("dashboard:customer_home"))

    def test_admin_analytics_and_csv_export_with_formula_sanitization(self):
        # Create a ticket with a formula-like subject to verify CSV sanitization
        Ticket.objects.create(
            application=self.app,
            customer=self.customer1,
            subject="=HYPERLINK(\"http://evil.example\")",
            description="Formula test",
            priority=Ticket.Priority.CRITICAL,
        )

        # Customer blocked from analytics and CSV export
        self.client.force_login(self.customer1)
        self.assertEqual(
            self.client.get(reverse("dashboard:admin_analytics")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("dashboard:admin_tickets_export_csv")).status_code, 403
        )

        # Admin views analytics
        self.client.force_login(self.admin)
        analytics_res = self.client.get(
            reverse("dashboard:admin_analytics"), {"days": "30", "application": self.app.slug}
        )
        self.assertEqual(analytics_res.status_code, 200)
        self.assertEqual(analytics_res.context["analytics"]["summary"]["total_tickets"], 4)
        self.assertIn("analytics-charts-data", analytics_res.content.decode())

        # Admin exports CSV
        csv_res = self.client.get(
            reverse("dashboard:admin_tickets_export_csv"),
            {"priority": Ticket.Priority.CRITICAL},
        )
        self.assertEqual(csv_res.status_code, 200)
        self.assertEqual(csv_res["Content-Type"], "text/csv; charset=utf-8")
        csv_text = csv_res.content.decode("utf-8")
        self.assertIn("'=HYPERLINK", csv_text)
        self.assertNotIn(self.t_new.ticket_number, csv_text)
