# Support Hub

A centralized, multi-application ticketing and bug-tracking platform built with **Django 6 + Django REST Framework** and a transparent glassmorphic **Next.js (App Router)** frontend.

Designed for a solo-operated workflow with strictly two user roles:
- **Administrator** (platform owner): manages applications, customers, tickets, statuses, priorities, public replies, private internal notes, analytics, and platform settings.
- **Customer**: registers (with optional admin approval), submits bug/error/feature-request tickets for active applications, uploads supporting attachments, tracks progress, replies, and reopens eligible resolved tickets.

---

## Key Features

### Ticket & Bug Management
- Unique auto-generated ticket numbers (e.g., `SUP-2026-00001`).
- Categories (`Bug`, `Error`, `Feature Request`, `General Support`), priorities (`Low`, `Medium`, `High`, `Critical`), and lifecycle statuses (`New`, `Acknowledged`, `In Progress`, `Waiting for User`, `Fixed`, `Closed`, `Rejected`, `Reopened`).
- Slide-over ticket detail drawer with chronological conversation, private internal notes (never exposed to customers), and immutable `TicketHistory` audit trail.
- **Attention Highlighting**: `New`, `Reopened`, and customer-replied tickets are prioritized at the top of Admin **Recent Tickets** and highlighted across both **Recent Tickets** and **All Tickets** until addressed by the administrator.

### Multi-Application Portal
- Manage multiple software applications with logos, versions, release notes, and active/inactive toggles.
- Includes `seed_applications` command for default sample apps (*E-Way Bill Generator*, *Excel Automation Tool*, *Invoice Processing Tool*).

### Security & File Protection
- Custom email-based `User` model (`accounts.User`) with role enforcement and login brute-force lockout (`LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_SECONDS`).
- Optional **customer registration approval** workflow toggleable in Admin Settings / Profile.
- Ticket attachments (PNG, JPG/JPEG, PDF, TXT, LOG, MP4) stored outside `MEDIA_ROOT` in `private_media/` and served exclusively through authenticated ownership-checked download views.
- CSRF protection, CSV formula-injection sanitization on exports, and server-side validation.

### Notifications & Analytics
- In-app notifications and SMTP email alerts (`console` backend by default in development).
- Admin analytics charts (by status, priority, category, application, and 30-day trend) plus CSV export.
- Light and Dark transparent glassmorphic themes across the Next.js UI.

---

## Tech Stack

- **Backend**: Python, Django `6.1.4`, Django REST Framework `3.18.3`, `django-cors-headers`, Pillow, `python-dotenv`
- **Frontend**: Next.js `16.5.3` (App Router), React `19.3.1`, TypeScript `5`, Tailwind CSS `4.3.3`, `lucide-react`
- **Database**: SQLite (development) / PostgreSQL (production via `requirements-prod.txt`)

---

## Project Structure

```text
.
├── accounts/        # Custom User model, auth, profile, role permissions, login lockout
├── api/             # REST API (/api/v1/) endpoints, serializers, permissions, and tests
├── applications/    # Multi-application catalog management and seed command
├── dashboard/       # Admin & customer dashboards, analytics, CSV export, platform settings
├── notifications/   # In-app notification tracking and SMTP email service
├── supporthub/      # Django project settings, URLs, health check, security tests
├── templates/       # Server-rendered Django templates & email templates
├── tickets/         # Ticket, comment, private attachment, and audit history models/views
├── frontend/        # Next.js 16 App Router glassmorphic UI (proxies /api/* to Django)
├── .env.example     # Sample environment variables
├── DEPLOYMENT.md    # Production Gunicorn, PostgreSQL, and Nginx guide
├── requirements.txt
└── requirements-prod.txt
```

---

## Local Development Setup

### 1. Backend (Django)

```powershell
# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
Copy-Item .env.example .env

# Run migrations and seed initial data
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_applications

# Start the Django backend on http://127.0.0.1:8000
python manage.py runserver
```

### 2. Frontend (Next.js)

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser. `frontend/next.config.ts` automatically proxies `/api/*`, `/tickets/attachments/*`, `/media/*`, and `/dashboard/admin/tickets/export.csv` to `DJANGO_API_ORIGIN` (default `http://127.0.0.1:8000`).

---

## Running Tests & Checks

### Backend Test Suite
```powershell
python manage.py test
```

### Frontend Typecheck & Lint
```powershell
cd frontend
npx tsc --noEmit
npm run lint
```

---

## Production Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for PostgreSQL, `requirements-prod.txt`, Gunicorn, `DJANGO_SECURE_SSL_REDIRECT`, Nginx TLS reverse-proxy rules, and `GET /healthz/`.
