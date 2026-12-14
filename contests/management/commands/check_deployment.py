from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import Client

from contests.models import Contest, Revision
from manager.oauth_registration import ready


class Command(BaseCommand):
    help = "Verify production configuration, middleware, health and draft isolation"

    def handle(self, **options):
        if not settings.PRODUCTION or settings.DEBUG or connection.vendor != "mysql":
            raise CommandError("Run inside the production Python image")
        if not (
            settings.SESSION_COOKIE_SECURE
            and settings.SESSION_COOKIE_HTTPONLY
            and settings.CSRF_COOKIE_SECURE
            and settings.SECURE_SSL_REDIRECT
        ):
            raise CommandError("Insecure transport settings")
        client = Client(enforce_csrf_checks=True, HTTP_HOST=settings.HOST)
        if client.get("/health/", secure=True).status_code != 200:
            raise CommandError("Health check failed")
        if client.get("/health/").status_code != 301:
            raise CommandError("HTTP redirect failed")
        if client.post("/logout/", secure=True).status_code != 403:
            raise CommandError("CSRF protection failed")
        for path in (
            "/contests/",
            "/analyze/",
            "/c/1/progress/",
            "/c/1/builder/",
            "/c/1/configuration/",
            "/api/v1/1/people/",
            "/export/1/reservation.csv",
        ):
            r = client.get(path, secure=True)
            if r.status_code != 302 or not r.url.startswith("/login/"):
                raise CommandError("Unexpected anonymous access")
        held = 0
        for c in Contest.objects.filter(host="ar.wikipedia.org"):
            if c.simulation_only:
                if (
                    c.status != "draft"
                    or c.policys.exists()
                    or c.records.filter(category="episode").exists()
                    or c.appeals_enabled
                ):
                    raise CommandError("Draft isolation failed")
                held += 1
        if not ready(settings):
            raise CommandError(
                "OAuth consumer missing or inconsistent with the registered application"
            )
        self.stdout.write(
            f"Security checks passed. Held drafts {held}, revisions {Revision.objects.count()}, OAuth binding verified"
        )
