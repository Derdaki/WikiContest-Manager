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
