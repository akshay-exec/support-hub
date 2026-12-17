"""System healthcheck view for load balancers and uptime monitoring."""

from django.db import connection
from django.http import JsonResponse


def healthcheck_view(request):
    """Verify application and database responsiveness without leaking internals."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"}, status=200)
