"""Isolated Django live server and browser. OAuth identity is only a test DB fixture."""

import os
from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.utils.timezone import now
from playwright.sync_api import sync_playwright

from contests.models import Contest, Identity, Membership


@pytest.mark.skipif(not os.getenv("WCM_BROWSER"), reason="Set WCM_BROWSER to a Chromium executable")
@pytest.mark.parametrize("width,height", [(390, 844), (1280, 800)])
def test_browser(live_server, client, width, height):
    u = User.objects.create_user("wm-1")
    Identity.objects.create(user=u, name="Editor", subject="1")
    c = Contest.objects.create(
        name="اختبار",
        roots=["Wikipedia:X"],
        rules_title="Wikipedia:X",
        start=now(),
        end=now() + timedelta(days=1),
        host="en.wikipedia.org",
    )
    Membership.objects.create(contest=c, user=u, role="owner")
    client.force_login(u)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=os.environ["WCM_BROWSER"])
        page = b.new_page(viewport={"width": width, "height": height})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(live_server.url)
        assert page.locator("html").get_attribute("dir") == "rtl"
        if os.environ.get("WCM_SHOTS"):
            page.screenshot(path=os.path.join(os.environ["WCM_SHOTS"], f"home-{width}.png"))
        page.fill("#new", "5")
        assert page.locator("#sum").text_content() == "5 + 2 = 7 > 3"
        page.click("#theme")
        assert "dark" in page.locator("html").get_attribute("class")
        page.context.add_cookies(
            [
                {
                    "name": settings.SESSION_COOKIE_NAME,
                    "value": client.cookies[settings.SESSION_COOKIE_NAME].value,
                    "url": live_server.url,
                }
            ]
        )
        for url in ["/new/", f"/c/{c.pk}/overview/", f"/c/{c.pk}/rules/"]:
            response = page.goto(live_server.url + url)
            assert response.status == 200 and page.url.endswith(url)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.fill("[name=combined]", "3")
        page.click("form .primary")
        page.locator(".panel").wait_for(timeout=4000)
        if os.environ.get("WCM_SHOTS"):
            page.screenshot(path=os.path.join(os.environ["WCM_SHOTS"], f"rules-{width}.png"))
        assert not errors
        b.close()


@pytest.mark.skipif(not os.getenv("WCM_BROWSER"), reason="Set WCM_BROWSER to a Chromium executable")
def test_arabic_wizard_in_browser(live_server, client, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from io import StringIO
    from unittest.mock import MagicMock

    from django.core.management import call_command

    from contests.wiki import iso

    user = User.objects.create_user("wm-71")
    Identity.objects.create(user=user, name="Test organizer", subject="71")
    client.force_login(user)
    wiki = MagicMock()
    wiki.discover.return_value = (
        [
            {"title": "Wikipedia:Fixture", "pageid": 51},
            {"title": "Wikipedia:Fixture/Rules", "pageid": 52},
            {"title": "Wikipedia:Fixture/List", "pageid": 53},
        ],
        False,
    )

    def rev(pid):
        content = "* [[مقالة أولى]] [[User:Example]]" if pid == 53 else "Fixture"
        return {
            "revid": pid,
            "parentid": 0,
            "timestamp": iso(now() - timedelta(hours=2)),
            "slots": {"main": {"content": content}},
        }

    wiki.read.side_effect = lambda pid, **kw: iter([rev(pid)])
    wiki.revisions.side_effect = lambda pid, *args: iter([rev(pid)])
    monkeypatch.setattr("contests.views.Wiki", lambda host: wiki)
    monkeypatch.setattr("contests.sync.Wiki", lambda host: wiki)
    with ThreadPoolExecutor(max_workers=1) as worker, sync_playwright() as p:

        def db(fn, *args, **kwargs):
            return worker.submit(fn, *args, **kwargs).result(timeout=15)

        browser = p.chromium.launch(headless=True, executable_path=os.environ["WCM_BROWSER"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(6000)
        page.context.add_cookies(
            [
                {
                    "url": live_server.url,
                    "name": settings.SESSION_COOKIE_NAME,
                    "value": client.cookies[settings.SESSION_COOKIE_NAME].value,
                }
            ]
        )
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def check_page(path):
            page.wait_for_url(live_server.url + path)
            assert page.locator("html").get_attribute("dir") == "rtl"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        page.goto(live_server.url + "/new/")
        check_page("/new/")
        for name, value in {
            "name": "مسابقة تجريبية",
            "homepage": "https://ar.wikipedia.org/wiki/Wikipedia:Fixture",
            "rules": "https://ar.wikipedia.org/wiki/Wikipedia:Fixture/Rules",
            "start": str(now().date() - timedelta(days=1)),
            "end": str(now().date() + timedelta(days=1)),
        }.items():
            page.fill(f"#id_{name}", value)
        page.click("main button.primary")
        page.wait_for_url("**/sources/")
        c = db(Contest.objects.get)
        path = f"/c/{c.pk}/"
        check_page(path + "sources/")
        source = db(c.sources.get, pageid=53)
        page.select_option(f"select[name=kind{db(c.sources.get, pageid=51).pk}]", "support")
        page.select_option(f"select[name=kind{source.pk}]", "new")
        page.click("main button.primary")
        page.click(f'a[href="../parser/{source.pk}/"]')
        check_page(path + f"parser/{source.pk}/")
        page.select_option("#id_mode", "list")
        page.fill("#id_section", "الثقافة")
        page.click("main button[name=save]")
        check_page(path + "sources/")
        for step in range(2):
            page.goto(live_server.url + path + "quality/")
            check_page(path + "quality/")
            page.click('button[value="queued"]')
            check_page(path + "overview/")
            db(call_command, "sync", stdout=StringIO())
            db(c.refresh_from_db)
            assert c.quality["issues"] == 0 and c.status == "draft"
            if not step:
                page.goto(live_server.url + path + "rules/")
                page.fill("#id_combined", "3")
                page.fill("#id_evidence", "اختبار مستقل")
                page.check("#id_confirm")
                page.click("button[name=save]")
                check_page(path + "quality/")
        page.goto(live_server.url + path + "quality/")
        page.click('button[value="active"]')
        check_page(path + "overview/")
        db(c.refresh_from_db)
        assert c.status == "active" and db(c.records.filter(category="reservation").count) == 1
        page.click('form[action="/logout/"] button')
        check_page("/")
        page.goto(live_server.url + "/contests/")
        assert page.url.startswith(live_server.url + "/login/")
        assert not errors
        browser.close()
