# Support Hub — Production Deployment Guide

## 1. Environment & Dependencies

Install production packages (includes Gunicorn, PostgreSQL driver, and WhiteNoise):

```bash
pip install -r requirements-prod.txt
```

Generate a strong `DJANGO_SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create `.env` from `.env.example` and configure:
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY=<generated-50-plus-char-key>`
- `DJANGO_ALLOWED_HOSTS=support.yourdomain.com`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://support.yourdomain.com`
- PostgreSQL settings (`DB_ENGINE=django.db.backends.postgresql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`)
- SMTP settings (`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`)

## 2. Database, Static Files & Initial Admin

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
python manage.py seed_applications
```

## 3. Running with Gunicorn

```bash
gunicorn supporthub.wsgi:application \
  --bind 127.0.0.1:8000 \
  --workers 3 \
  --timeout 60
```

## 4. Reverse Proxy (Nginx + HTTPS) Security Rules

- Terminate TLS/HTTPS at Nginx and forward `X-Forwarded-Proto: https` and `Host`.
- Serve `/static/` from `STATIC_ROOT` (`staticfiles/`) and `/media/` from `MEDIA_ROOT` (`media/`) for application logos/avatars.
- **NEVER expose `private_media/` (`PRIVATE_STORAGE_ROOT`) directly via Nginx** — all ticket attachments must only be served through `/tickets/attachments/<id>/download/`, which enforces authentication and ticket ownership checks.
- Point uptime/load-balancer health checks to `GET /healthz/`.
