"""
File upload validation and multi-file form field helpers for ticket attachments.

Validates:
- File extension against allowed whitelist (.png, .jpg, .jpeg, .pdf, .txt, .log, .mp4)
- File size (> 0 bytes and <= configured maximum)
- Actual file content / magic bytes (using Pillow for images and header checks for PDF/MP4/text)
"""

import os

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from dashboard.models import PlatformSettings

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf", ".txt", ".log", ".mp4"}

IMAGE_FORMATS_BY_EXT = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
}


def get_max_attachment_bytes() -> int:
    """Return configured max attachment size in bytes."""
    try:
        mb = PlatformSettings.get_solo().max_attachment_size_mb
    except Exception:
        mb = getattr(settings, "MAX_ATTACHMENT_SIZE_MB", 25)
    return max(1, int(mb)) * 1024 * 1024


def validate_attachment_file(uploaded_file) -> None:
    """Validate extension, size, and actual file signature/content."""
    if not uploaded_file:
        return

    filename = getattr(uploaded_file, "name", "") or ""
    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type '{ext or 'unknown'}' for '{filename}'. "
            "Allowed types: PNG, JPG, JPEG, PDF, TXT, LOG, MP4."
        )

    size = getattr(uploaded_file, "size", 0) or 0
    if size <= 0:
        raise ValidationError(f"Uploaded file '{filename}' is empty.")

    max_bytes = get_max_attachment_bytes()
    if size > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(
            f"File '{filename}' exceeds the maximum allowed size of {max_mb} MB."
        )

    # Read sample bytes for content verification, then always reset pointer.
    uploaded_file.seek(0)
    header = uploaded_file.read(4096)
    uploaded_file.seek(0)

    if ext in IMAGE_FORMATS_BY_EXT:
        expected_format = IMAGE_FORMATS_BY_EXT[ext]
        try:
            with Image.open(uploaded_file) as img:
                img_format = (img.format or "").upper()
                img.verify()
            if img_format != expected_format:
                raise ValidationError(
                    f"File '{filename}' content ({img_format or 'unknown'}) does not match its {ext} extension."
                )
        except ValidationError:
            raise
        except (UnidentifiedImageError, OSError, Exception):
            raise ValidationError(
                f"File '{filename}' is not a valid {expected_format} image."
            )
        finally:
            uploaded_file.seek(0)

    elif ext == ".pdf":
        if not header.lstrip().startswith(b"%PDF-"):
            raise ValidationError(
                f"File '{filename}' does not appear to be a valid PDF document."
            )

    elif ext == ".mp4":
        # ISO Base Media File Format: 4-byte box size followed by 'ftyp'
        if len(header) < 12 or header[4:8] != b"ftyp":
            raise ValidationError(
                f"File '{filename}' does not appear to be a valid MP4 video."
            )

    elif ext in {".txt", ".log"}:
        if b"\x00" in header:
            raise ValidationError(
                f"File '{filename}' contains binary data and is not a valid text/log file."
            )
        try:
            header.decode("utf-8")
        except UnicodeDecodeError:
            try:
                header.decode("latin-1")
            except UnicodeDecodeError:
                raise ValidationError(
                    f"File '{filename}' could not be decoded as a text/log file."
                )


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """Form field accepting zero, one, or multiple uploaded files."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            "widget",
            MultipleFileInput(
                attrs={
                    "class": "form-control",
                    "accept": ".png,.jpg,.jpeg,.pdf,.txt,.log,.mp4",
                }
            ),
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if not data:
            return []
        if isinstance(data, (list, tuple)):
            cleaned = [single_file_clean(item, initial) for item in data if item]
        else:
            cleaned = [single_file_clean(data, initial)]
        for f in cleaned:
            validate_attachment_file(f)
        return cleaned
