"""
Software application models managed by the platform administrator.
"""

from django.db import models
from django.utils.text import slugify


class Application(models.Model):
    """Represents a software product supported in Support Hub."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    current_version = models.CharField(max_length=50, default="1.0.0")
    logo = models.ImageField(upload_to="applications/logos/", blank=True, null=True)
    release_info = models.TextField(
        blank=True,
        help_text="Optional release notes or version information.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "application"
        verbose_name_plural = "applications"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "application"
            slug_candidate = base_slug
            counter = 1
            while Application.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                counter += 1
                slug_candidate = f"{base_slug}-{counter}"
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} (v{self.current_version})"
