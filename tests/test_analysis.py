import json
from datetime import timedelta
from unittest.mock import MagicMock

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils.timezone import now

from contests.analysis import counts, drain, process, request_work, take
from contests.detection import infer, preliminary
from contests.models import Analysis, Contest, Identity, Membership
from contests.presets import DEV, LISTS, REG, ROOT, RULES
from contests.quick import validate
from contests.sync import Busy
from contests.wiki import Unavailable, iso, link

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    u = User.objects.create_user("organizer")
    Identity.objects.create(user=u, name="Organizer", subject="413")
    client.force_login(u)
    return u


@pytest.fixture
def contest(client, owner):
    result = client.post(
        "/analyze/",
        {"homepage": "https://en.wikipedia.org/wiki/Wikipedia:Challenge", "combined": 1},
    )
    assert result.status_code == 302
    return Contest.objects.get()


@pytest.fixture
def wiki():
    w = MagicMock()
    root = "Wikipedia:Challenge"
    titles = [
        "",
        "/Reservations",
        "/Development",
        "/Participants",
        "/Reports/Test",
        "/Results",
        "/style.css",
        "/Rules",
        "/Documentation",
    ]
    w.discover.return_value = (
        [{"title": root + t, "pageid": i + 1} for i, t in enumerate(titles)],
        False,
    )
    at = iso(now() - timedelta(days=1))

    def rev(page):
        text = {
            1: "Contest",
            2: "* [[First]] [[User:Ada]]\n* [[Second]] [[User:Ada]]",
            3: "{{Work|user=Ada|article=Third|status=active}}",
            4: "{{Entrant|user=Ada|status=accepted}}",
            8: "reserve 2 articles within 48 hours",
        }.get(page, "")
        return {
            "revid": page + 100,
            "parentid": 0,
            "timestamp": at,
            "slots": {"main": {"content": text}},
        }

    w.read.side_effect = lambda page, **kw: iter([rev(page)])
    w.revisions.side_effect = lambda page, *args: iter([rev(page)])
    return w


def test_private_queue(contest, owner, wiki, client, monkeypatch):
    c = contest
    assert c.status == "draft" and c.analysis.state == "queued"
    assert not request_work(c, owner)
    monkeypatch.setattr("contests.analysis.Wiki", lambda host: wiki)
    call_command("sync")
    c.refresh_from_db()
    assert c.analysis.state == "done" and c.quality["issues"] == 0
    assert c.sources.get(pageid=2).kind == "new"
    assert c.sources.get(pageid=3).kind == "development"
    assert c.sources.get(pageid=4).kind == "registration"
    assert c.sources.get(pageid=5).kind == "submission"
    assert c.analysis.suggestions and c.sources.get(pageid=7).kind == "ignored"
    assert c.records.filter(category="reservation").count() == 3
    assert not c.policys.exists() and not c.records.filter(category="episode").exists()
    assert not c.notices.filter(kind="episode").exists()
    url = f"/c/{c.pk}/"
    for section in [
        "overview",
        "progress",
        "settings",
        "sources",
        "reports",
        "quality",
        "people",
        "rules",
        "episode",
        "profile/?person=Ada",
    ]:
        path = section if "?" in section else section + "/"
        response = client.get(url + path)
        assert response.status_code == 200
    cases = client.get(url + "episode/")
    assert cases.context["number"] == 1
    evidence = cases.context["examples"][0]
    assert evidence["before"] == 0 and evidence["peak"] == 3 and evidence["excess"] == 2
    assert len(evidence["items"]) == 3 and len(evidence["timeline"]) == 3
    assert b"oldid=" in cases.content and b"diff=" in cases.content
    assert client.get(f"/export/{c.pk}/reservation.xlsx").status_code == 200
    assert c.status == "draft" and not c.records.filter(category="episode").exists()
    assert request_work(c, owner)
    drain()
    assert c.records.filter(category="reservation").count() == 3
    assert c.sources.get(pageid=2).history.count() == 1


def test_checkpoint_pause_resume_and_cancel(contest, wiki, client):
    c = contest
    url = f"/c/{c.pk}/analysis/"
    assert client.get(url).status_code == 405
    assert process(c.pk, wiki, seconds=0).state == "queued"
    assert client.post(url, {"action": "pause"}).status_code == 302
    with pytest.raises(Busy):
        take(c.pk)
    client.post(url, {"action": "resume"})
    process(c.pk, wiki)
    c.refresh_from_db()
    assert c.analysis.state == "done"
    client.post(url, {"action": "start"})
    original = wiki.revisions.side_effect

    def cancel(page, *args):
        client.post(url, {"action": "cancel"})
        return original(page, *args)

    wiki.revisions.side_effect = cancel
    with pytest.raises(Busy):
        process(c.pk, wiki)
    c.refresh_from_db()
    assert c.analysis.state == "cancelled" and c.lease is None and c.records.count() > 0
    assert client.post(url, {"action": "arbitrary"}).status_code == 403


def test_verification_retries(contest, owner, wiki, monkeypatch):
    c = contest
    Analysis.objects.filter(contest=c).update(preferences={"min_bytes": 4000})
    fetch = MagicMock(
        side_effect=[
            {"missing": True, "vacant": True, "points": []},
            Unavailable("not found"),
            {"redirect": True, "points": []},
        ]
    )
    monkeypatch.setattr("contests.analysis.sizes", fetch)
    a = process(c.pk, wiki, batch=1)
    assert a.state == "queued" and counts(a)["remaining"] == 1 and counts(a)["checked"] == 1
    target = a.target
    assert request_work(c, owner, "pause")
    assert request_work(c, owner, "resume")
    a = process(c.pk, wiki, batch=1)
    assert a.state == "partial" and counts(a)["failed"] == 1 and a.target == target
    assert request_work(c, owner, "retry")
    a = process(c.pk, wiki)
    assert counts(a)["remaining"] == 0 and counts(a)["failed"] == 0 and counts(a)["checked"] == 2
    assert a.progress["review"] == 1 and a.state == "partial" and fetch.call_count == 3


def test_backoff_interruption(contest, wiki):
    c = contest
    exc = Unavailable("rate")
    exc.retry_after = 600
    wiki.discover.side_effect = exc
    a = process(c.pk, wiki)
    assert a.state == "backoff" and (a.next_run - now()).total_seconds() > 590
    with pytest.raises(Busy):
        take(c.pk)
    Analysis.objects.filter(contest=c).update(next_run=now())
    take(c.pk)
    with pytest.raises(Busy):
        take(c.pk)
    Contest.objects.filter(pk=c.pk).update(lease=now() - timedelta(hours=1))
    wiki.discover.side_effect = None
    assert process(c.pk, wiki).state == "done"


def test_held_draft_user_requested_only(client, owner, monkeypatch):
    client.post("/analyze/", {"homepage": link("ar.wikipedia.org", ROOT)})
    c = Contest.objects.get()
    w = MagicMock()
    w.discover.return_value = ([{"title": LISTS[0], "pageid": 21}], False)
    rev = {
        "revid": 23,
        "timestamp": iso(c.start + timedelta(hours=1)),
        "slots": {
            "main": {"content": "{{تقدم تطوير مقالة مشروع ويكي/صف|المقالة=مثال|المستخدم=اسم}}"}
        },
    }
    w.read.side_effect = lambda *a, **kw: iter([rev])
    w.revisions.side_effect = lambda *a: iter([rev])
    monkeypatch.setattr("contests.analysis.Wiki", lambda host: w)
    monkeypatch.setattr(
        "contests.analysis.sizes", lambda *a: {"missing": True, "vacant": True, "points": []}
    )
    call_command("sync")
    c.refresh_from_db()
    assert c.status == "draft" and c.synced and c.simulation_only
    assert c.records.filter(category="reservation").count() == 1
    assert client.post(f"/c/{c.pk}/control/", {"op": "active"}).status_code == 403
    assert not c.policys.exists()
    call_command("sync")
    assert w.discover.call_count == 1


def test_roles_and_templates(contest, owner, wiki, client):
    c = contest
    process(c.pk, wiki)
    c.refresh_from_db()
    base = f"/c/{c.pk}/"
    config = client.get(base + "configuration/").json()
    assert validate(config)
    assert client.post(base + "configuration/").status_code == 302
    assert owner.savedsetup_set.count() == 1
    good = SimpleUploadedFile("contest.json", json.dumps(config).encode())
    assert client.post("/analyze/", {"import": 1, "configuration": good}).status_code == 302
    clone = Contest.objects.exclude(pk=c.pk).get()
    assert clone.status == "draft" and not clone.records.exists() and not clone.policys.exists()
    for malicious in (
        dict(config, status="active"),
        dict(config, homepage="https://example.org/wiki/Project:Bad"),
        dict(config, preferences={"command": 1}),
    ):
        with pytest.raises(ValueError):
            validate(malicious)
    ids = list(c.sources.filter(kind="support").values_list("pk", flat=True))
    assert client.post(base + "bulk/", {"kind": "ignored", "picked": ids}).status_code == 302
    assert c.sources.filter(pk__in=ids, kind="ignored").count() == len(ids)
    Membership.objects.filter(contest=c).update(role="viewer")
    for op in ("analysis", "configuration", "bulk"):
        assert client.post(base + op + "/", {}).status_code == 403
    assert client.get(base + "progress/").status_code == 200
    c.memberships.all().delete()
    assert client.get(base + "progress/").status_code == 404


def test_other_formats():
    table = "{|\n! Article !! Participant !! Status\n|-\n| [[Title]] || [[User:Ada]] || done\n|}"
    kind, cfg, _ = infer("Project:Challenge/Development", table)
    assert kind == "development" and cfg["mode"] == "table"
    assert infer("Projet:Concours/Inscriptions", "* [[Utilisateur:Ada]]")[0] == "registration"
    assert infer("Wikipedia:Test/Reservations", "unknown")[0] == "pending"
    assert infer("Wikipedia:Competition", "plain text")[0] == "support"
    from contests.parsing import extract

    rows = "{|\n! رقم !! المشارك\n|-\n| 0 || {{مس|تجربة}} (مثال)\n|-\n| 1 || {{مس|مثال آخر}}\n|}"
    kind, cfg, _ = infer("ويكيبيديا:مسابقة/المشاركون", rows)
    assert kind == "registration"
    assert [r["user"] for r in extract(rows, cfg, kind)] == ["مثال آخر"]
    c = Contest(host="ar.wikipedia.org", roots=[ROOT], rules_title=RULES)
    for title, kind in [
        (DEV, "development"),
        (REG, "registration"),
        (RULES, "rules"),
        (LISTS[0], "new"),
        (ROOT + "/تقارير/اسم", "submission"),
        (REG + "/مثال", "submission"),
    ]:
        assert preliminary(c, title)[0] == kind


def test_onboarding_and_demo(client, owner):
    assert client.get("/analyze/").status_code == 200
    client.logout()
    assert client.get("/analyze/").status_code == 302
    assert client.get("/demo/").context["number"] == 2
    assert client.get("/demo/?mode=separate").context["number"] == 0
    assert not Contest.objects.exists()


@pytest.mark.parametrize("width,height", [(390, 844), (1280, 800)])
def test_v2_browser(width, height, live_server, owner, client, wiki, monkeypatch):
    import os
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path

    from django.conf import settings
    from playwright.sync_api import sync_playwright

    if not os.getenv("WCM_BROWSER"):
        pytest.skip("Chromium executable required")
    monkeypatch.setattr("contests.analysis.Wiki", lambda host: wiki)
    with ThreadPoolExecutor(max_workers=1) as pool, sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=os.environ["WCM_BROWSER"])
        page = b.new_page(viewport={"width": width, "height": height})
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.context.add_cookies(
            [
                {
                    "url": live_server.url,
                    "name": settings.SESSION_COOKIE_NAME,
                    "value": client.cookies[settings.SESSION_COOKIE_NAME].value,
                }
            ]
        )

        def check(label):
            assert page.locator("html").get_attribute("dir") == "rtl"
            if os.getenv("WCM_SHOTS"):
                page.screenshot(path=str(Path(os.environ["WCM_SHOTS"]) / f"v2-{label}-{width}.png"))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), label

        page.goto(live_server.url + "/analyze/")
        check("quick")
        page.fill("#id_homepage", "https://en.wikipedia.org/wiki/Wikipedia:Challenge")
        page.fill("#id_combined", "1")
        page.click("main button.primary")
        page.wait_for_url("**/overview/")
        check("queue")
        page.click('button[value="pause"]')
        page.click('button[value="resume"]')
        pool.submit(drain).result(timeout=20)
        page.reload()
        check("overview")
        page.click('main a[href="/c/' + page.url.split("/c/")[1].split("/")[0] + '/sources/"]')
        check("sources")
        assert page.locator(".branch[data-excluded]:visible").count() == 0
        page.check("#show-hidden")
        assert page.locator(".branch[data-excluded]:visible").count() > 0
        page.click('.side a[href$="/episode/"]')
        page.click(".evidence summary >> nth=0")
        check("evidence")
        assert page.locator(".entry").count() == 3
        page.click(".evidence a[href*='profile']")
        check("profile")
        page.click('.side a[href$="/reports/"]')
        check("reports")
        page.click("#theme")
        check("dark")
        page.goto(live_server.url + "/demo/")
        check("demo")
        assert not errors
        b.close()


def test_scenario_reports_are_private(contest, owner, client, wiki):
    c = contest
    process(c.pk, wiki)
    profile = client.get(f"/c/{c.pk}/profile/?person=Ada")
    assert len(profile.context["private_cases"]) == 1 and b"oldid=" in profile.content
    assert client.get(f"/c/{c.pk}/people/?sort=-episodes").context["pg"][0].episodes == 1
    url = f"/api/v1/{c.pk}/episode/?scenario=configured"
    data = client.get(url).json()
    assert data["total"] == 1 and data["meta"]["private_simulation"]
    assert data["rows"][0]["items"][0]["rid"] and data["meta"]["review_required"]
    for ext in ("csv", "xlsx"):
        r = client.get(f"/export/{c.pk}/episode.{ext}?scenario=configured")
        assert r.status_code == 200 and len(r.content) > 400
    assert not c.records.filter(category="episode").exists()
    c.memberships.update(role="reviewer")
    assert client.get(url).status_code == 403


def test_article_throttle_stops_after_four_retries(contest, wiki, monkeypatch, owner):
    Analysis.objects.filter(contest=contest).update(preferences={"min_bytes": 4000})
    exc = Unavailable("Retry later")
    exc.retry_after = 900
    fee = MagicMock(side_effect=exc)
    monkeypatch.setattr("contests.analysis.sizes", fee)
    for n in range(1, 6):
        a = process(contest.pk, wiki)
        assert a.progress["attempts"] == n
        if n < 5:
            assert a.state == "backoff" and (a.next_run - now()).total_seconds() > 890
            Analysis.objects.filter(pk=a.pk).update(next_run=now())
    assert a.state == "failed" and not a.failures and request_work(contest, owner, "retry")
    assert fee.call_count == 5


def test_approved_incremental_updates(contest, wiki, owner, monkeypatch):
    c = contest
    process(c.pk, wiki)
    c.refresh_from_db()
    c.policys.create(
        version=1, actor=owner, effective=c.start, config={"global": 1}, evidence="Approved test"
    )
    c.status = "active"
    c.synced = now() - timedelta(minutes=15)
    c.save()
    monkeypatch.setattr("contests.analysis.Wiki", lambda host: wiki)
    drain()
    assert c.records.filter(category="episode").count() == 1
    assert wiki.discover.call_count == 1
    c.refresh_from_db()
    c.discovered = now() - timedelta(hours=8)
    c.synced = now() - timedelta(minutes=15)
    c.save()
    wiki.discover.return_value[0].append(
        {"title": "Wikipedia:Challenge/Reservations Part B", "pageid": 12}
    )
    drain()
    assert wiki.discover.call_count == 2 and c.sources.get(pageid=12).kind == "pending"
    assert c.notices.filter(kind="uncertain").count() == 1
    assert c.notices.filter(kind="episode").count() == 1


def test_numeric_registration_status_needs_confirmation(contest, owner, client, wiki):
    text = "{{ويكيبيديا:مسابقة الأرز/مشترك|مستخدم=اسم|حالة=1}}"
    k, cfg, _why = infer("ويكيبيديا:مسابقة الأرز/المشاركون", text)
    assert k == "pending" and cfg["mode"] == "template" and "accepted" not in cfg
    process(contest.pk, wiki)
    s = contest.sources.create(title="Wikipedia:Challenge/Registry", pageid=30, kind=k, parser=cfg)
    url = f"/c/{contest.pk}/control/"
    fields = {"op": "classify", f"kind{s.pk}": "registration"}
    client.post(url, fields)
    s.refresh_from_db()
    assert s.kind == "pending"
    client.post(url, {**fields, f"accept{s.pk}": "1"})
    s.refresh_from_db()
    assert s.kind == "registration" and s.parser["accepted"] == "1"
    assert Contest(
        host="ar.wikipedia.org", roots=[ROOT.replace("ويكيبيديا:", "وب:")]
    ).simulation_only
