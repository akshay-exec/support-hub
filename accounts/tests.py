"""Tests for custom User model, authentication flows, rate limiting, and profile security."""

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from dashboard.models import PlatformSettings

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_customer_enforces_customer_role(self):
        user = User.objects.create_user(
            email="Customer@Example.com",
            password="StrongPassword123!",
            first_name="Jane",
            last_name="Doe",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.assertEqual(user.email, "customer@example.com")
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_customer)
        self.assertFalse(user.is_admin)

    def test_create_superuser_sets_admin_role(self):
        admin = User.objects.create_superuser(
            email="owner@supporthub.local",
            password="OwnerStrongPassword123!",
            first_name="Site",
            last_name="Owner",
        )
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_admin)
        self.assertFalse(admin.is_customer)


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
)
class AuthFlowTests(TestCase):
    def setUp(self):
        cache.clear()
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

    def test_customer_registration_requires_approval_by_default_and_blocks_escalation(self):
        response = self.client.post(
            reverse("accounts:register"),
            data={
                "first_name": "Bob",
                "last_name": "Tester",
                "email": "bob@example.com",
                "company_name": "Acme Corp",
                "phone": "555-0101",
                "password1": "ComplexPass999!",
                "password2": "ComplexPass999!",
                # Attempted privilege escalation fields
                "role": "admin",
                "is_staff": "true",
                "is_superuser": "true",
                "is_approved": "true",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        new_user = User.objects.get(email="bob@example.com")
        self.assertEqual(new_user.role, User.Role.CUSTOMER)
        self.assertFalse(new_user.is_staff)
        self.assertFalse(new_user.is_superuser)
        self.assertFalse(new_user.is_approved)
        self.assertContains(response, "Registration Submitted")

        # Unapproved customer cannot sign in yet
        login_res = self.client.post(
            reverse("accounts:login"),
            data={"email": "bob@example.com", "password": "ComplexPass999!"},
        )
        self.assertContains(login_res, "pending administrator approval")

    def test_customer_registration_auto_logs_in_when_approval_not_required(self):
        settings_obj = PlatformSettings.get_solo()
        settings_obj.require_customer_approval = False
        settings_obj.save()

        response = self.client.post(
            reverse("accounts:register"),
            data={
                "first_name": "Carol",
                "last_name": "Instant",
                "email": "carol@example.com",
                "password1": "ComplexPass999!",
                "password2": "ComplexPass999!",
            },
            follow=True,
        )
        new_user = User.objects.get(email="carol@example.com")
        self.assertTrue(new_user.is_approved)
        self.assertRedirects(response, reverse("dashboard:customer_home"))

    def test_registration_blocked_when_disabled(self):
        settings_obj = PlatformSettings.get_solo()
        settings_obj.allow_customer_registration = False
        settings_obj.save()

        response = self.client.get(reverse("accounts:register"))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Customer Registration Disabled", status_code=403)

    def test_login_role_redirects(self):
        res_customer = self.client.post(
            reverse("accounts:login"),
            data={"email": "customer@example.com", "password": "StrongPassword123!"},
            follow=True,
        )
        self.assertRedirects(res_customer, reverse("dashboard:customer_home"))
        self.client.post(reverse("accounts:logout"))

        res_admin = self.client.post(
            reverse("accounts:login"),
            data={"email": "owner@supporthub.local", "password": "OwnerPassword123!"},
            follow=True,
        )
        self.assertRedirects(res_admin, reverse("dashboard:admin_home"))

    @override_settings(LOGIN_MAX_ATTEMPTS=3, LOGIN_LOCKOUT_SECONDS=300)
    def test_login_rate_limiting_locks_after_max_attempts(self):
        login_url = reverse("accounts:login")
        for _ in range(3):
            res = self.client.post(
                login_url,
                data={"email": "customer@example.com", "password": "WrongPassword!"},
            )
            self.assertEqual(res.status_code, 200)

        # 4th attempt should be rate-limited even with correct password
        blocked = self.client.post(
            login_url,
            data={"email": "customer@example.com", "password": "StrongPassword123!"},
        )
        self.assertEqual(blocked.status_code, 429)
        self.assertContains(blocked, "Too many failed login attempts", status_code=429)

    def test_logout_requires_post(self):
        self.client.force_login(self.customer)
        get_res = self.client.get(reverse("accounts:logout"))
        self.assertEqual(get_res.status_code, 405)

        post_res = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(post_res, reverse("accounts:login"))

    def test_profile_update_and_password_change(self):
        self.client.force_login(self.customer)
        res = self.client.post(
            reverse("accounts:profile"),
            data={
                "form_type": "profile",
                "first_name": "Alicia",
                "last_name": "Customer",
                "company_name": "Updated Co",
                "phone": "555-9999",
                "email_notifications_enabled": "on",
                "role": "admin",  # Ignored
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.first_name, "Alicia")
        self.assertEqual(self.customer.company_name, "Updated Co")
        self.assertEqual(self.customer.role, User.Role.CUSTOMER)

        pwd_res = self.client.post(
            reverse("accounts:profile"),
            data={
                "form_type": "password",
                "old_password": "StrongPassword123!",
                "new_password1": "EvenStrongerPass456!",
                "new_password2": "EvenStrongerPass456!",
            },
            follow=True,
        )
        self.assertEqual(pwd_res.status_code, 200)
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.check_password("EvenStrongerPass456!"))

    def test_password_reset_flow(self):
        res = self.client.post(
            reverse("accounts:password_reset"),
            data={"email": "customer@example.com"},
            follow=True,
        )
        self.assertRedirects(res, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        body = mail.outbox[0].body
        self.assertIn("/accounts/reset/", body)

    def test_admin_can_toggle_customer_approval_in_profile_while_customer_cannot(self):
        # Customer attempting to disable approval via profile POST must have no effect
        self.client.force_login(self.customer)
        cust_get = self.client.get(reverse("accounts:profile"))
        self.assertNotContains(cust_get, "require_customer_approval")
        self.client.post(
            reverse("accounts:profile"),
            data={
                "form_type": "profile",
                "first_name": "Alice",
                "last_name": "Customer",
                "require_customer_approval": "",
            },
        )
        self.assertTrue(PlatformSettings.get_solo().require_customer_approval)

        # Admin can toggle approval OFF and back ON in their profile
        self.client.force_login(self.admin)
        admin_get = self.client.get(reverse("accounts:profile"))
        self.assertContains(admin_get, "require_customer_approval")

        self.client.post(
            reverse("accounts:profile"),
            data={
                "form_type": "profile",
                "first_name": "Site",
                "last_name": "Owner",
                "require_customer_approval": "",
            },
            follow=True,
        )
        self.assertFalse(PlatformSettings.get_solo().require_customer_approval)

        self.client.post(
            reverse("accounts:profile"),
            data={
                "form_type": "profile",
                "first_name": "Site",
                "last_name": "Owner",
                "require_customer_approval": "on",
            },
            follow=True,
        )
        self.assertTrue(PlatformSettings.get_solo().require_customer_approval)
