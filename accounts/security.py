"""
Security helpers for authentication protection and login rate limiting.
"""

import hashlib

from django.conf import settings
from django.core.cache import cache


def get_client_ip(request) -> str:
    """Return client IP from REMOTE_ADDR (avoids untrusted X-Forwarded-For spoofing)."""
    return (request.META.get("REMOTE_ADDR") or "unknown").strip()


def _hash_key(prefix: str, value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]
    return f"auth:{prefix}:{digest}"


def _attempt_keys(request, email: str) -> tuple[str, str]:
    ip = get_client_ip(request)
    normalized_email = (email or "").strip().lower()
    pair_key = _hash_key("pair", f"{ip}|{normalized_email}")
    ip_key = _hash_key("ip", ip)
    return pair_key, ip_key


def is_login_rate_limited(request, email: str) -> bool:
    """Check whether login attempts for this IP/email pair or IP exceeded limits."""
    max_attempts = getattr(settings, "LOGIN_MAX_ATTEMPTS", 5)
    ip_max_attempts = max_attempts * 3
    pair_key, ip_key = _attempt_keys(request, email)
    pair_attempts = cache.get(pair_key, 0)
    ip_attempts = cache.get(ip_key, 0)
    return pair_attempts >= max_attempts or ip_attempts >= ip_max_attempts


def record_failed_login(request, email: str) -> None:
    """Increment failed login counters for IP/email pair and IP address."""
    lockout_seconds = getattr(settings, "LOGIN_LOCKOUT_SECONDS", 900)
    pair_key, ip_key = _attempt_keys(request, email)

    for key in (pair_key, ip_key):
        current = cache.get(key)
        if current is None:
            cache.set(key, 1, timeout=lockout_seconds)
        else:
            try:
                cache.incr(key)
            except ValueError:
                cache.set(key, 1, timeout=lockout_seconds)


def reset_login_attempts(request, email: str) -> None:
    """Clear the IP/email failure counter after successful authentication."""
    pair_key, _ = _attempt_keys(request, email)
    cache.delete(pair_key)
