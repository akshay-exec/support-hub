"""
Custom User model and manager for Support Hub.

Supports strictly two roles:
- Administrator (platform owner)
- Customer (external user reporting issues)
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager using email as the unique authentication identifier."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Create and save a standard Customer user.

        Role escalation via create_user is blocked; customers can never be
        granted staff, superuser, or administrator privileges here.
        """
        extra_fields["role"] = User.Role.CUSTOMER
        extra_fields["is_staff"] = False
        extra_fields["is_superuser"] = False
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save the platform Administrator superuser."""
        extra_fields["role"] = User.Role.ADMIN
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        extra_fields["is_approved"] = True

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model authenticating via email with strict role separation."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        CUSTOMER = "customer", "Customer"

    username = None
    email = models.EmailField("email address", unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
        db_index=True,
    )
    company_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", blank=True, null=True)
    is_approved = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether an administrator has approved this customer account.",
    )
    email_notifications_enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "user"
        verbose_name_plural = "users"

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if self.is_superuser:
            self.role = self.Role.ADMIN
            self.is_staff = True
            self.is_approved = True
        elif self.role == self.Role.ADMIN:
            self.is_approved = True
        elif self.role == self.Role.CUSTOMER:
            self.is_staff = False
            self.is_superuser = False
        super().save(*args, **kwargs)

    @property
    def is_admin(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_customer(self) -> bool:
        return self.role == self.Role.CUSTOMER and not self.is_superuser

    @property
    def display_name(self) -> str:
        full_name = self.get_full_name().strip()
        return full_name or self.email

    def __str__(self) -> str:
        return f"{self.display_name} ({self.get_role_display()})"
