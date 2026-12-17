"""Tests for Application model, management views, customer catalog, and seed command."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Application

User = get_user_model()


class ApplicationModelTests(TestCase):
    def test_slug_auto_generation_and_uniqueness(self):
        app1 = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.1.0",
        )
        self.assertEqual(app1.slug, "e-way-bill-generator")
        self.assertTrue(app1.is_active)
        self.assertEqual(str(app1), "E-Way Bill Generator (v2.1.0)")


class ApplicationManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="owner@supporthub.local",
            password="OwnerPassword123!",
            first_name="Site",
            last_name="Owner",
        )
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="Customer",
        )
        self.active_app = Application.objects.create(
            name="E-Way Bill Generator",
            current_version="2.4.0",
            description="Generates GST e-Way bills.",
            is_active=True,
        )
        self.inactive_app = Application.objects.create(
            name="Legacy Tax Tool",
            current_version="0.9.0",
            description="Retired product.",
            is_active=False,
        )

    def test_customer_forbidden_from_admin_application_routes(self):
        self.client.force_login(self.customer)
        routes = [
            reverse("applications:admin_list"),
            reverse("applications:admin_create"),
            reverse("applications:admin_edit", args=[self.active_app.slug]),
        ]
        for url in routes:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 403)

        toggle_res = self.client.post(
            reverse("applications:admin_toggle_active", args=[self.active_app.slug])
        )
        self.assertEqual(toggle_res.status_code, 403)
        self.active_app.refresh_from_db()
        self.assertTrue(self.active_app.is_active)

    def test_admin_can_list_filter_create_edit_and_toggle_applications(self):
        self.client.force_login(self.admin)

        list_res = self.client.get(reverse("applications:admin_list"))
        self.assertEqual(list_res.status_code, 200)
        self.assertContains(list_res, "E-Way Bill Generator")
        self.assertContains(list_res, "Legacy Tax Tool")

        inactive_only = self.client.get(
            reverse("applications:admin_list"), {"status": "inactive"}
        )
        self.assertContains(inactive_only, "Legacy Tax Tool")
        self.assertNotContains(inactive_only, "E-Way Bill Generator")

        create_res = self.client.post(
            reverse("applications:admin_create"),
            data={
                "name": "Invoice Processing Tool",
                "slug": "",
                "current_version": "3.0.0",
                "description": "Processes invoices.",
                "release_info": "Initial release",
                "is_active": "on",
            },
            follow=True,
        )
        self.assertRedirects(create_res, reverse("applications:admin_list"))
        created = Application.objects.get(name="Invoice Processing Tool")
        self.assertEqual(created.slug, "invoice-processing-tool")
        self.assertTrue(created.is_active)

        edit_res = self.client.post(
            reverse("applications:admin_edit", args=[created.slug]),
            data={
                "name": "Invoice Processing Tool",
                "slug": created.slug,
                "current_version": "3.1.0",
                "description": "Processes invoices faster.",
                "release_info": "v3.1.0 speed update",
                "is_active": "on",
            },
            follow=True,
        )
        self.assertRedirects(edit_res, reverse("applications:admin_list"))
        created.refresh_from_db()
        self.assertEqual(created.current_version, "3.1.0")

        # Toggle requires POST
        get_toggle = self.client.get(
            reverse("applications:admin_toggle_active", args=[created.slug])
        )
        self.assertEqual(get_toggle.status_code, 405)

        post_toggle = self.client.post(
            reverse("applications:admin_toggle_active", args=[created.slug]),
            follow=True,
        )
        self.assertRedirects(post_toggle, reverse("applications:admin_list"))
        created.refresh_from_db()
        self.assertFalse(created.is_active)

    def test_customer_sees_only_active_applications(self):
        self.client.force_login(self.customer)
        list_res = self.client.get(reverse("applications:customer_list"))
        self.assertEqual(list_res.status_code, 200)
        self.assertContains(list_res, "E-Way Bill Generator")
        self.assertNotContains(list_res, "Legacy Tax Tool")

        active_detail = self.client.get(
            reverse("applications:customer_detail", args=[self.active_app.slug])
        )
        self.assertEqual(active_detail.status_code, 200)

        inactive_detail = self.client.get(
            reverse("applications:customer_detail", args=[self.inactive_app.slug])
        )
        self.assertEqual(inactive_detail.status_code, 404)

    def test_seed_applications_command_is_idempotent(self):
        out = StringIO()
        call_command("seed_applications", stdout=out)
        self.assertTrue(Application.objects.filter(name="Excel Automation Tool").exists())
        self.assertTrue(Application.objects.filter(name="Invoice Processing Tool").exists())

        out2 = StringIO()
        call_command("seed_applications", stdout=out2)
        self.assertIn("0 new application(s) created", out2.getvalue())
