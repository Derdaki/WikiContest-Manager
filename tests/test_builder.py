import os
from datetime import timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.utils.timezone import now

from contests.analysis import process, request_work
from contests.engine import delta
from contests.models import Analysis, Contest, Identity, Membership, Person, Revision, Source
from contests.parsing import key
from contests.presets import ROOT
from contests.sync import evaluate, materialize
from contests.wiki import iso
from contests.workflow import rankings

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    u = User.objects.create_user("manager")
    Identity.objects.create(user=u, name="Manager", subject="8")
    client.force_login(u)
    return u


def create(owner):
    c = Contest.objects.create(
        name="Spring",
        host="fr.wikipedia.org",
        roots=["Projet:Test"],
        rules_title="Projet:Test",
        start=now().replace(microsecond=0) - timedelta(hours=3),
        end=now() + timedelta(days=2),
    )
    Membership.objects.create(user=owner, contest=c, role="owner")
    s = Source.objects.create(
        contest=c,
        title="Projet:Test/Équipe",
        pageid=1,
        section="Main",
        kind="development",
        checked=c.end,
    )
    Revision.objects.create(
        source=s,
        rid=10,
        parent=0,
        at=c.start + timedelta(minutes=10),
        delta=delta([], [{"user": "Ada", "article": "Article", "state": "active"}]),
    )
    return c


def post(client, c, op="plan", **kw):
    data = {"op": op, "revision": c.config_version}
    if op == "plan":
        data.update(
            scope="type",
            category="development",
            metric0="net_bytes",
            threshold0=5000,
            logic="all",
            evidence="Published #44",
            auto="on",
            limit=2,
        )
    r = client.post(f"/c/{c.pk}/builder/", {**data, **kw})
    c.refresh_from_db()
    return r


def history(w, title, need, end, prior):
    t = need["start"]
    return {
        "title": title,
        "advanced": True,
        "from": iso(t),
        "through": iso(end),
        "baseline": {"rid": 25, "size": 20000, "at": iso(t - timedelta(minutes=1))},
        "points": [
            {
                "rid": 26,
                "parent": 25,
                "size": 25000,
                "at": iso(t + timedelta(minutes=1)),
                "actor": "Ada",
                "actor_id": 7,
                "bot": False,
            }
        ],
    }


def test_independent_queues_and_profiles(client, owner, monkeypatch):
    a, b = create(owner), create(owner)
    lookup = MagicMock(side_effect=history)
    monkeypatch.setattr("contests.analysis.history.read", lookup)
    for c, n in ((a, 5000), (b, 10000)):
        assert post(client, c, threshold0=n).status_code == 302
        assert not c.policys.exists()
        assert request_work(c, owner)
        Analysis.objects.filter(contest=c).update(phase="articles")
        assert post(client, c).status_code == 403
    for c, state in ((b, "active"), (a, "completed")):
        process(c.pk, MagicMock())
        c.refresh_from_db()
        assert c.analysis.state == "done" and c.status == "draft"
        assert c.records.get(category="reservation").state == state
        assert not c.records.filter(category="episode").exists()
        for path in ["profile/?person=Ada", "reservation/"]:
            res = client.get(f"/c/{c.pk}/" + path)
            assert (
                res.status_code == 200
                and b"oldid=25" in res.content
                and b"<progress" in res.content
            )
        assert c.articles.count() == 1 and not c.decisions.exists()
    assert lookup.call_count == 2
    assert post(client, a, "adopt", authorization="Authorized").status_code == 200
    assert not a.policys.exists()
    assert post(client, a, "adopt", confirm=1, authorization="Authorized").status_code == 302
    assert a.policys.get().config["development"] == 2 and a.synced is None and a.status == "draft"
    assert not b.policys.exists()


def test_builder_safeguards(client, owner):
    c = create(owner)
    assert post(client, c, threshold0=0).status_code == 200
    assert post(client, c, revision=0).status_code == 302
    assert not Analysis.objects.filter(contest=c).exists()
    Person.objects.create(contest=c, key=key("Manager"), name="Manager")
    assert post(client, c).status_code == 403
    c = create(owner)
    c.roots = [ROOT]
    c.host = "ar.wikipedia.org"
    c.save()
    assert c.simulation_only
    assert post(client, c).status_code == 403
    assert post(client, c, "adopt", confirm=1, authorization="test").status_code == 403
    assert not c.policys.exists()
    assert b'id="rule-editor"' not in client.get(f"/c/{c.pk}/builder/").content
    m = c.memberships.get()
    m.role = "reviewer"
    m.save()
    assert client.get(f"/c/{c.pk}/builder/").status_code == 403
    assert post(client, c).status_code == 403


def test_manual_confirmation_held_and_scored(client, owner):
    c = create(owner)
    assert post(client, c, metric0="manual", auto="").status_code == 302
    assert (
        post(client, c, "scoring", fixed_development=4, quality_max=3, max_points=6).status_code
        == 302
    )
    assert post(client, c, "adopt", confirm=1, authorization="Reviewed").status_code == 302
    c.status = "active"
    c.save()

    def refresh():
        cut = now()
        materialize(c, evaluate(c, cut), cut)
        c.refresh_from_db()
        return c.records.get(category="reservation")

    def review(r, action, quality=""):
        return client.post(
            f"/c/{c.pk}/review/",
            {"key": r.key, "action": action, "reason": "Verified manually", "quality": quality},
        ).status_code

    r = refresh()
    assert r.state == "active" and review(r, "unlock") == 403 and review(r, "accepted") == 403
    owner.wiki.aliases = ["Ada"]
    owner.wiki.save()
    assert review(r, "manual") == 403
    owner.wiki.aliases = []
    owner.wiki.save()
    assert review(r, "manual") == 302 and review(r, "manual") == 403
    r = refresh()
    assert r.state == "held" and Person.objects.get(contest=c).active == 1
    assert review(r, "unlock") == 302
    r = refresh()
    assert r.state == "completed" and Person.objects.get(contest=c).active == 0
    assert review(r, "accepted") == 403 and review(r, "accepted", 5) == 403
    assert review(r, "accepted", 3) == 302
    assert rankings(c) == [("Ada", 6)]
    assert c.decisions.count() == 3


@pytest.mark.parametrize("width,height", [(390, 844), (1280, 860)])
def test_builder_browser(width, height, live_server, client, owner):
    from playwright.sync_api import sync_playwright

    if not os.getenv("WCM_BROWSER"):
        pytest.skip("Chromium required")
    c = create(owner)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=os.environ["WCM_BROWSER"])
        page = b.new_page(viewport={"width": width, "height": height})
        page.set_default_timeout(5000)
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
        page.goto(f"{live_server.url}/c/{c.pk}/builder/")
        assert page.locator("html").get_attribute("dir") == "rtl"
        page.select_option("#id_scope", "type")
        page.select_option("#id_category", "development")
        page.fill("#id_limit", "2")
        page.select_option("#id_metric0", "net_bytes")
        page.fill("#id_threshold0", "5000")
        page.fill("#id_evidence", "قرار اللجنة")
        assert "5000" in page.locator("#rule-preview").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if os.getenv("WCM_SHOTS"):
            page.screenshot(
                path=str(Path(os.environ["WCM_SHOTS"]) / f"v2-builder-{width}.png"), full_page=True
            )
        page.click("#rule-editor button.primary")
        page.wait_for_selector(".saved-rule")
        assert "5000" in page.locator(".saved-rule").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors
        b.close()


def test_rate_limit_still_applies(owner, client, monkeypatch):
    from types import SimpleNamespace

    from contests import access

    monkeypatch.setattr(access, "time", SimpleNamespace(time=lambda: 1800))
    c = create(owner)
    url = f"/api/v1/{c.pk}/people/"
    for _ in range(90):
        assert client.get(url).status_code == 200
    assert client.get(url).status_code == 429


def test_rule_discovery_tracks_source_revision(client, owner):
    c = create(owner)
    Source.objects.create(contest=c, title=c.rules_title, pageid=4, kind="rules")
    w = MagicMock()
    w.revisions.return_value = [
        {
            "revid": i,
            "parentid": i - 1 if i > 1 else 0,
            "timestamp": iso(c.start + timedelta(seconds=i)),
            "slots": {"main": {"content": f"Add {i * 5000} bytes"}},
        }
        for i in (1, 2)
    ]
    assert request_work(c, owner)
    Analysis.objects.filter(contest=c).update(phase="history")
    process(c.pk, w)
    c.refresh_from_db()
    assert c.analysis.suggestions == [["added_bytes", 10000, "Add 10000 bytes", 2]]
    assert not c.policys.exists() and b"oldid=2" in client.get(f"/c/{c.pk}/rules/").content
