"""Phase 9 security hardening, header, healthcheck, and query optimization tests."""

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from applications.models import Application
from tickets.models import Ticket

User = get_user_model()


class SecurityAndOptimizationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="owner@supporthub.local",
            password="OwnerPassword123!",
            first_name="Site",
            last_name="Owner",
        )
        self.customer = User.objects.create_user(
            email="alice@example.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="One",
        )
        self.app = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.4.0",
            is_active=True,
        )

    def test_healthcheck_returns_ok(self):
        res = self.client.get(reverse("healthcheck"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok"})

    def test_passwords_are_hashed_with_pbkdf2(self):
        self.assertTrue(self.customer.password.startswith("pbkdf2_sha256$"))
        self.assertNotIn("StrongPassword123!", self.customer.password)

    def test_csrf_enforced_on_post_endpoints(self):
        csrf_client = Client(enforce_csrf_checks=True)
        res = csrf_client.post(
            reverse("accounts:login"),
            data={"email": "alice@example.com", "password": "StrongPassword123!"},
        )
        self.assertEqual(res.status_code, 403)

    def test_login_prevents_open_redirect(self):
        res = self.client.post(
            f"{reverse('accounts:login')}?next=https://evil.example/phish",
            data={"email": "alice@example.com", "password": "StrongPassword123!"},
        )
        self.assertRedirects(res, reverse("dashboard:home"), fetch_redirect_response=False)

    def test_security_headers_present(self):
        res = self.client.get(reverse("accounts:login"))
        self.assertEqual(res["X-Frame-Options"], "DENY")
        self.assertEqual(res["X-Content-Type-Options"], "nosniff")
        self.assertEqual(res["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_admin_ticket_list_has_constant_queries_no_n_plus_one(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from dashboard.models import PlatformSettings

        PlatformSettings.get_solo()
        self.client.force_login(self.admin)

        for i in range(2):
            Ticket.objects.create(
                application=self.app,
                customer=self.customer,
                subject=f"Warmup {i}",
                description="Details",
            )
        with CaptureQueriesContext(connection) as ctx_small:
            res1 = self.client.get(reverse("tickets:admin_list"))
        self.assertEqual(res1.status_code, 200)

        for i in range(10):
            Ticket.objects.create(
                application=self.app,
                customer=self.customer,
                subject=f"Extra {i}",
                description="Details",
            )
        with CaptureQueriesContext(connection) as ctx_large:
            res2 = self.client.get(reverse("tickets:admin_list"))
        self.assertEqual(res2.status_code, 200)

        # Query count must stay constant regardless of ticket volume (no N+1)
        self.assertEqual(len(ctx_small), len(ctx_large))
        self.assertLessEqual(len(ctx_large), 10)
