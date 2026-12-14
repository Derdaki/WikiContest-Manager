"""Smoke-test only the anonymous public interface with a fresh browser context."""

import os

from playwright.sync_api import sync_playwright

ORIGIN = "https://wikicontest-manager.toolforge.org"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get("WCM_BROWSER"))
        for width, height in ((390, 844), (1280, 800)):
            page = browser.new_page(
                viewport={"width": width, "height": height}, color_scheme="light"
            )
            errors = []
            page.on("pageerror", lambda exc, errors=errors: errors.append(str(exc)))
            response = page.goto(ORIGIN + "/")
            assert response.status == 200 and page.locator("html").get_attribute("dir") == "rtl"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.locator("#sum").text_content() == "2 + 2 = 4 > 3"
            page.fill("#new", "1")
            assert page.locator("#sum").text_content() == "1 + 2 = 3 ≤ 3"
            page.click("#theme")
            assert "dark" in page.locator("html").get_attribute("class")
            page.click('a[href="/demo/"]')
            page.wait_for_url("**/demo/")
            assert page.locator(".evidence").count() == 2
            page.locator(".evidence > summary").first.click()
            assert page.locator(".evidence[open] .entry").first.is_visible()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.click('a[href="?mode=separate"]')
            page.wait_for_url("**/demo/?mode=separate")
            assert page.locator(".evidence").count() == 0
            page.click('a[href="/language/en/"]')
            page.wait_for_selector("html[lang=en]")
            assert page.locator("html").get_attribute("dir") == "ltr"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            cookies = page.context.cookies()
            assert any(
                c["name"] == "sessionid"
                and c["secure"]
                and c["httpOnly"]
                and c["sameSite"] == "Lax"
                for c in cookies
            )
            page.click('a[href="/language/fr/"]')
            page.wait_for_selector("html[lang=fr]")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors
            print(
                width,
                height,
                "RTL, calculator, theme, demo evidence and both limits, EN/FR, secure session passed",
            )
            page.context.close()
        browser.close()


if __name__ == "__main__":
    main()
