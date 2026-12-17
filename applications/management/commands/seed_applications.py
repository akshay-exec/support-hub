"""Seed default software applications for Support Hub."""

from django.core.management.base import BaseCommand

from applications.models import Application

DEFAULT_APPLICATIONS = [
    {
        "name": "E-Way Bill Generator",
        "current_version": "2.4.0",
        "description": "Desktop utility for generating, validating, and bulk-exporting GST e-Way bills.",
        "release_info": "v2.4.0: Added JSON batch validation and improved GST portal error diagnostics.",
        "is_active": True,
    },
    {
        "name": "Excel Automation Tool",
        "current_version": "1.8.2",
        "description": "Automated spreadsheet reconciliation, macro-free formatting, and report consolidation.",
        "release_info": "v1.8.2: Faster multi-workbook merging and memory optimizations for large XLSX files.",
        "is_active": True,
    },
    {
        "name": "Invoice Processing Tool",
        "current_version": "3.1.0",
        "description": "PDF and tabular invoice extraction, tax verification, and accounting export tool.",
        "release_info": "v3.1.0: Enhanced HSN summary parsing and CSV/Tally export presets.",
        "is_active": True,
    },
]


class Command(BaseCommand):
    help = "Create default software applications if they do not already exist."

    def handle(self, *args, **options):
        created_count = 0
        for item in DEFAULT_APPLICATIONS:
            _, created = Application.objects.get_or_create(
                name=item["name"],
                defaults=item,
            )
            if created:
                created_count += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_count} new application(s) created, "
                f"{len(DEFAULT_APPLICATIONS) - created_count} already existed."
            )
        )
