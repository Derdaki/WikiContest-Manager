"""End-to-end checks for a disposable database with synthetic provider responses."""

import base64
import hashlib
import secrets
from datetime import timedelta
from io import StringIO
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils.timezone import now

from contests.models import Contest, Identity
from contests.wiki import iso


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    HOST="testserver",
    SESSION_COOKIE_SECURE=True,
    CSRF_COOKIE_SECURE=True,
    CALLBACK="https://testserver/oauth/callback/",
)
class OrganizerFlow(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True, HTTP_HOST="testserver")
        override = override_settings(
            OAUTH_ID=secrets.token_hex(16), OAUTH_SECRET=secrets.token_hex(32)
        )
        override.enable()
        self.addCleanup(override.disable)

    def post(self, path, data, expected=302):
        token = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        response = self.client.post(
            path, data, secure=True, HTTP_ORIGIN="https://testserver", HTTP_X_CSRFTOKEN=token
        )
        self.assertEqual(response.status_code, expected, path)
        return response

    def sign_in(self, n):
        response = self.client.get("/login/", secure=True)
        self.assertEqual(response.status_code, 302)
        dest = urlsplit(response.url)
        self.assertEqual(
            (dest.scheme, dest.hostname, dest.path),
            ("https", "meta.wikimedia.org", "/w/rest.php/oauth2/authorize"),
        )
        params = parse_qs(dest.query)
        self.assertEqual(params["redirect_uri"], [settings.CALLBACK])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertNotIn("client_secret", params)
        state, verifier, _ = self.client.session["oauth"]
        self.assertEqual(params["state"], [state])
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        self.assertEqual(params["code_challenge"], [challenge])
        old = self.client.session.session_key
        code = secrets.token_urlsafe()
        token = secrets.token_urlsafe()
        with (
            patch("contests.access.requests.post") as exchange,
            patch("contests.access.requests.get") as profile,
        ):
            exchange.return_value.status_code = 200
            exchange.return_value.json.return_value = {"access_token": token}
            profile.return_value.status_code = 200
            profile.return_value.json.return_value = {"sub": str(n), "username": f"Tester {n}"}
            r = self.client.get("/oauth/callback/", {"state": state, "code": code}, secure=True)
            self.assertEqual(r.status_code, 302)
            self.assertEqual(r.url, "/contests/")
            self.assertEqual(exchange.call_args.kwargs["data"]["code_verifier"], verifier)
            self.assertFalse(exchange.call_args.kwargs["allow_redirects"])
            self.assertFalse(profile.call_args.kwargs["allow_redirects"])
            self.assertEqual(
                self.client.get(
                    "/oauth/callback/", {"state": state, "code": code}, secure=True
                ).status_code,
                400,
            )
            self.assertEqual(exchange.call_count, 1)
        self.assertNotEqual(old, self.client.session.session_key)
        self.assertFalse(Session.objects.filter(session_key=old).exists())
        self.assertNotIn("oauth", self.client.session)
        self.assertNotIn(token, str(dict(self.client.session)))
        self.assertEqual(self.client.get("/contests/", secure=True).status_code, 200)
        cookie = self.client.cookies[settings.SESSION_COOKIE_NAME]
        self.assertTrue(cookie["secure"] and cookie["httponly"] and cookie["samesite"] == "Lax")
        self.assertLessEqual(self.client.session.get_expiry_age(), 28800)

    def test_callback_denial_and_timeout(self):
        for age in (0, 601):
            self.client.get("/login/", secure=True)
            session = self.client.session
            state, verifier, when = session["oauth"]
            session["oauth"] = [state, verifier, when - age]
            session.save()
            data = {"state": state}
            data.update({"code": "test"} if age else {"error": "access_denied"})
            with patch("contests.access.requests.post") as exchange:
                self.assertEqual(
                    self.client.get("/oauth/callback/", data, secure=True).status_code, 400
                )
                exchange.assert_not_called()
            self.assertNotIn("oauth", self.client.session)
        self.assertFalse(Identity.objects.exists())

    def test_logout_requires_csrf_and_invalidates_session(self):
        self.sign_in(1)
        old = self.client.session.session_key
        self.assertEqual(self.client.get("/logout/", secure=True).status_code, 405)
        self.assertEqual(self.client.post("/logout/", secure=True).status_code, 403)
        self.assertEqual(self.post("/logout/", {}).url, "/")
        self.assertFalse(Session.objects.filter(session_key=old).exists())
        self.assertEqual(self.client.get("/contests/", secure=True).status_code, 302)

    def test_arabic_full_lifecycle(self):
        self.sign_in(1)
        today = now().date()
        setup = {
            "name": "مسابقة تجريبية",
            "homepage": "https://ar.wikipedia.org/wiki/Wikipedia:Test",
            "rules": "https://ar.wikipedia.org/wiki/Wikipedia:Test/Rules",
            "language": "ar",
            "start": str(today - timedelta(days=1)),
            "end": str(today + timedelta(days=1)),
            "cap": 50,
            "interval": 5,
            "zone": "UTC",
        }
        wiki = MagicMock()
        wiki.discover.return_value = (
            [
                {"pageid": 1, "title": "Wikipedia:Test"},
                {"pageid": 2, "title": "Wikipedia:Test/Rules"},
                {"pageid": 3, "title": "Wikipedia:Test/Work"},
            ],
            False,
        )
        with patch("contests.views.Wiki", return_value=wiki):
            self.post("/new/", setup)
        c = Contest.objects.get()
        self.assertEqual(c.memberships.get().role, "owner")
        self.assertEqual(c.status, "draft")
        root = f"/c/{c.pk}/"
        self.assertContains(self.client.get(root + "sources/", secure=True), 'lang="ar" dir="rtl"')
        source = c.sources.get(pageid=3)
        self.post(
            root + "control/",
            {
                "op": "classify",
                f"kind{source.pk}": "new",
                f"kind{c.sources.get(pageid=1).pk}": "support",
            },
        )

        def revision(page):
            body = "* [[كتاب]] [[User:Example]]" if page == 3 else "Rules"
            return {
                "revid": page,
                "timestamp": iso(c.start + timedelta(hours=1)),
                "parentid": 0,
                "slots": {"main": {"content": body}},
            }

        wiki.read.side_effect = lambda page, **kw: iter([revision(page)])
        wiki.revisions.side_effect = lambda page, *a: iter([revision(page)])
        parser = root + f"parser/{source.pk}/"
        with patch("contests.views.Wiki", return_value=wiki):
            self.assertContains(self.post(parser, {"mode": "list"}, 200), "كتاب")
            self.post(parser, {"mode": "list", "save": "1", "section": "أدب"})

        def process():
            self.post(root + "control/", {"op": "queued"})
            with patch("contests.sync.Wiki", return_value=wiki):
                call_command("sync", stdout=StringIO())
            c.refresh_from_db()
            self.assertEqual(c.status, "draft")
            self.assertEqual(c.quality["issues"], 0)

        process()
        self.assertEqual(c.records.filter(category="reservation").count(), 1)
        self.post(root + "rules/", {"combined": 3}, 200)
        self.assertFalse(c.policys.exists())
        self.post(
            root + "rules/",
            {"combined": 3, "confirm": "on", "save": "1", "evidence": "Synthetic fixture"},
        )
        process()
        self.post(root + "control/", {"op": "active"})
        c.refresh_from_db()
        self.assertEqual(c.status, "active")
        self.assertContains(self.client.get(root + "overview/", secure=True), "مسابقة تجريبية")
        self.assertEqual(
            self.client.get(f"/api/v1/{c.pk}/reservation/", secure=True).json()["total"], 1
        )
        owner = self.client
        self.client = Client(enforce_csrf_checks=True, HTTP_HOST="testserver")
        self.sign_in(2)
        self.assertEqual(self.client.get(root + "overview/", secure=True).status_code, 404)
        second = self.client
        self.client = owner
        self.post(root + "control/", {"op": "role", "subject": "2", "role": "organizer"})
        self.client = second
        self.assertEqual(self.client.get(root + "settings/", secure=True).status_code, 200)
        self.post(root + "control/", {"op": "role", "subject": "1", "role": "remove"}, 403)
        self.post(root + "control/", {"op": "paused"})
        self.post(root + "control/", {"op": "archived"})
        c.refresh_from_db()
        self.assertEqual(c.status, "archived")
        self.assertEqual(c.memberships.get(role="owner").user.wiki.subject, "1")
