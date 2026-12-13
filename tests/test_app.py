import sqlite3
from datetime import timedelta
from unittest.mock import MagicMock

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.utils.timezone import now

from contests.management.commands.backup import duplicate
from contests.models import (
    Audit,
    Contest,
    Decision,
    Identity,
    Membership,
    Notice,
    Person,
    Policy,
    Record,
    Source,
)
from contests.reports import safe
from contests.sync import Busy, discover, ingest, notify, run
from contests.wiki import Unavailable, iso
from contests.workflow import decide, rankings

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup(client):
    u = User.objects.create_user("wm-1")
    Identity.objects.create(user=u, name="Admin", subject="1")
    c = Contest.objects.create(
        name="C",
        roots=["Wikipedia:R"],
        rules_title="Wikipedia:R",
        host="en.wikipedia.org",
        start=now() - timedelta(days=1),
        end=now() + timedelta(days=1),
    )
    Membership.objects.create(contest=c, user=u, role="owner")
    client.force_login(u)
    return c, u


def rev(c, rid, body="* [[Book]] [[User:Ada]]"):
    return {
        "revid": rid,
        "parentid": rid - 1,
        "timestamp": iso(c.start + timedelta(hours=rid)),
        "slots": {"main": {"content": body}},
    }


def source(c):
    return Source.objects.create(contest=c, title="Wikipedia:R/X", pageid=1, kind="new")


def sync(c):
    s = source(c)
    w = MagicMock()
    w.revisions.return_value = [rev(c, 1), rev(c, 2, "* [[Next]] [[User:Ada]]")]
    run(c, w)
    return s, w


@pytest.mark.parametrize(
    "path",
    [
        "overview",
        "people",
        "reservation",
        "event",
        "issue",
        "episode",
        "scores",
        "settings",
        "notices",
        "sources",
        "rules",
        "quality",
    ],
)
def test_views(setup, client, path):
    c, _ = setup
    sync(c)
    r = client.get(f"/c/{c.pk}/{path}/")
    assert r.status_code == 200 and b'dir="rtl"' in r.content


def test_reprocess(setup):
    c, _ = setup
    s, w = sync(c)
    w.revisions.return_value = [rev(c, 2, "* [[Next]] [[User:Ada]]")]
    first = list(c.records.order_by("key").values_list("key", flat=True))
    run(c, w)
    assert first == list(c.records.order_by("key").values_list("key", flat=True))
    assert s.history.count() == 2 and c.coverage == "sufficient"


def test_resume(setup):
    c, _ = setup
    s = source(c)

    def interrupted():
        yield rev(c, 1)
        raise RuntimeError()

    with pytest.raises(RuntimeError):
        ingest(s, interrupted(), now())
    s.refresh_from_db()
    assert s.last == 1
    ingest(s, [rev(c, 1), rev(c, 2)], now())
    assert s.history.count() == 2 and s.last == 2


def test_lock(setup):
    c, _ = setup
    c.lease = now() + timedelta(minutes=2)
    c.save()
    with pytest.raises(Busy):
        run(c, MagicMock())


def test_gap(setup):
    c, _ = setup
    source(c)
    w = MagicMock()
    w.revisions.return_value = [rev(c, 2)]
    run(c, w)
    assert c.coverage == "partial"


def test_missing(setup):
    c, _ = setup
    source(c)
    w = MagicMock()
    w.revisions.side_effect = Unavailable("Missing")
    run(c, w)
    assert c.coverage == "partial" and c.quality["missing"] == 1


def test_hidden_purge(setup):
    c, _ = setup
    s, w = sync(c)
    w.revisions.return_value = [dict(rev(c, 2), texthidden=True)]
    run(c, w)
    assert not s.history.exists() and not c.records.exists() and c.coverage != "sufficient"


def test_detect_new(setup):
    c, _ = setup
    w = MagicMock()
    w.discover.return_value = ([{"title": "Wikipedia:New", "pageid": 5}], False)
    discover(c, w)
    discover(c, w)
    assert c.sources.count() == 1 and c.sources.first().kind == "pending"
    w.discover.return_value = ([{"title": "Wikipedia:Move", "pageid": 5}], False)
    discover(c, w)
    assert c.sources.count() == 1 and c.sources.first().title == "Wikipedia:Move"


def test_notifications(setup):
    c, _ = setup
    notify(c, "X", "Y", 123)
    notify(c, "X", "Y", 123)
    assert Notice.objects.count() == 1


@pytest.mark.parametrize(
    "action", ["dismissed", "warning", "confirmed", "resolved", "accepted", "rejected", "appealed"]
)
def test_self_review(setup, action):
    c, u = setup
    Record.objects.create(
        contest=c,
        key="x",
        participant="Admin",
        at=now(),
        category="reservation" if action in ("accepted", "rejected") else "episode",
    )
    with pytest.raises(PermissionDenied):
        decide(c, u, "x", action, "because")
    assert not Decision.objects.exists()


def test_review_audit(setup):
    c, u = setup
    Record.objects.create(contest=c, key="x", participant="Ada", at=now(), category="episode")
    decide(c, u, "x", "dismissed", "checked")
    assert Audit.objects.get().actor == u and Decision.objects.get().reason == "checked"
    assert rankings(c) is None


def test_unrelated_and_viewer(setup, client):
    c, u = setup
    Membership.objects.filter(user=u).update(role="viewer")
    assert client.post(f"/c/{c.pk}/control/", {"op": "active"}).status_code == 403
    assert client.get(f"/export/{c.pk}/people.csv").status_code == 403
    Membership.objects.filter(user=u).delete()
    u.is_superuser = True
    u.save()
    assert client.get(f"/c/{c.pk}/people/").status_code == 404
    assert client.get(f"/api/v1/{c.pk}/reservation/").status_code == 404


def test_anonymous(setup):
    c, _ = setup
    assert Client().post(f"/c/{c.pk}/control/", {"op": "active"}).status_code == 302


def test_csrf(setup):
    c, u = setup
    client = Client(enforce_csrf_checks=True)
    client.force_login(u)
    assert client.post(f"/c/{c.pk}/control/", {"op": "archived"}).status_code == 403


@pytest.mark.parametrize("fmt", ["csv", "json", "xlsx", "wiki"])
def test_export(setup, client, fmt):
    c, _ = setup
    sync(c)
    r = client.get(f"/export/{c.pk}/reservation.{fmt}")
    assert r.status_code == 200 and len(r.content) > 50


@pytest.mark.parametrize("val", ["=SUM()", "+cmd", "@cmd", "-1", "\t=1", "  =1", "\rvalue"])
def test_formula(val):
    assert safe(val).startswith("'")


def test_wizard_preview(setup, client, monkeypatch):
    c, _u = setup
    w = MagicMock()
    w.discover.return_value = ([{"title": "Wikipedia:Y", "pageid": 55}], False)
    monkeypatch.setattr("contests.views.Wiki", lambda host: w)
    r = client.post(
        "/new/",
        {
            "name": "Test",
            "homepage": "https://en.wikipedia.org/wiki/Wikipedia:Y",
            "rules": "https://en.wikipedia.org/wiki/Wikipedia:Y",
            "language": "ar",
            "start": "2026-12-10",
            "end": "2027-01-30",
            "zone": "UTC",
            "cap": 20,
            "interval": 5,
        },
    )
    assert r.status_code == 302
    d = Contest.objects.get(name="Test")
    s = d.sources.first()
    client.post(f"/c/{d.pk}/control/", {"op": "classify", f"kind{s.pk}": "new"})
    w.read.return_value = iter([rev(c, 1, "* [[Book]] [[User:Ada]] <script>alert(1)</script>")])
    r = client.post(f"/c/{d.pk}/parser/{s.pk}/", {"mode": "list"})
    assert b"Ada" in r.content and b"<script>alert" not in r.content
    s.refresh_from_db()
    assert s.parser == {} and not c.sources.exists()


def test_simulation_read_only(setup, client):
    c, _ = setup
    sync(c)
    url = f"/c/{c.pk}/rules/"
    r = client.post(url, {"combined": 3})
    assert r.status_code == 200 and not Policy.objects.exists()
    for n in [3, 4]:
        assert (
            client.post(
                url, {"combined": n, "save": 1, "confirm": "on", "evidence": "Organizer"}
            ).status_code
            == 302
        )
    assert [p.config["global"] for p in c.policys.all()] == [3, 4]


def test_oauth_state(client, settings, monkeypatch):
    settings.OAUTH_ID = "test"
    settings.OAUTH_SECRET = "sensitive-test-only"
    assert client.get("/login/").status_code == 302
    assert client.get("/oauth/callback/?state=no&code=bad").status_code == 400
    assert "oauth" not in client.session


def test_oauth_valid(client, settings, monkeypatch):
    settings.OAUTH_ID = "test"
    settings.OAUTH_SECRET = "sensitive-test-only"
    r = client.get("/login/")
    state = client.session["oauth"][0]
    assert "code_challenge" in r.url and "sensitive-test-only" not in r.url
    for fn, body in [
        ("post", {"access_token": "example"}),
        ("get", {"sub": 221, "username": "Editor"}),
    ]:
        obj = MagicMock(status_code=200)
        obj.json.return_value = body
        monkeypatch.setattr("contests.access.requests." + fn, MagicMock(return_value=obj))
    assert client.get("/oauth/callback/", {"state": state, "code": "test"}).status_code == 302
    assert client.get("/contests/").status_code == 200 and Identity.objects.get().subject == "221"
    assert client.get("/oauth/callback/", {"state": state, "code": "test"}).status_code == 400


def test_backup(tmp_path):
    p = tmp_path / "a"
    db = sqlite3.connect(p)
    db.execute("create table x(v int)")
    db.execute("insert into x values(42)")
    db.commit()
    db.close()
    duplicate(p, tmp_path / "b")
    duplicate(tmp_path / "b", tmp_path / "c")
    assert sqlite3.connect(tmp_path / "c").execute("select v from x").fetchone() == (42,)


def test_private_appeal(setup, client):
    c, _u = setup
    url = f"/appeals/{c.pk}/"
    outsider = Client()
    other = User.objects.create_user("wm-2")
    Identity.objects.create(user=other, name="Jane", subject="2")
    outsider.force_login(other)
    assert outsider.get(url).status_code == 403
    c.appeals_enabled = True
    c.save()
    assert client.post(url, {"message": "private content"}).status_code == 302
    case = c.appeals.get()
    assert b"private content" not in outsider.get(url).content
    assert (
        client.post(url, {"case": case.pk, "result": "resolved", "message": "ok"}).status_code
        == 403
    )
    assert (
        outsider.post(url, {"case": case.pk, "result": "resolved", "message": "ok"}).status_code
        == 403
    )
    Membership.objects.create(user=other, contest=c, role="reviewer")
    assert (
        outsider.post(url, {"case": case.pk, "result": "resolved", "message": "ok"}).status_code
        == 302
    )
    case.refresh_from_db()
    assert case.reviewer == other


def test_versioned_score_and_no_self_scoring(setup, client):
    c, u = setup
    c.status = "active"
    c.quality = {"issues": 0}
    c.synced = now()
    c.save()
    Policy.objects.create(
        contest=c,
        version=1,
        effective=c.start,
        config={"global": 3, "points_new": 5},
        evidence="Agreed",
    )
    Record.objects.create(
        contest=c,
        key="work",
        participant="Ada",
        category="reservation",
        at=now(),
        state="completed",
        data={"state": "completed", "kind": "new"},
    )
    decide(c, u, "work", "accepted", "Evidence checked")
    Policy.objects.create(
        contest=c,
        version=2,
        effective=now(),
        config={"global": 4, "points_new": 10},
        evidence="Agreed",
    )
    assert rankings(c) == [("Ada", 5)]
    scores = client.get(f"/api/v1/{c.pk}/scores/").json()
    assert scores["meta"]["provisional"] and scores["rows"] == [{"participant": "Ada", "points": 5}]
    assert client.get(f"/export/{c.pk}/scores.xlsx").status_code == 200
    Membership.objects.filter(user=u).update(role="viewer")
    assert client.get(f"/api/v1/{c.pk}/scores/").status_code == 403


def test_proposal_is_inert(setup):
    from contests.proposals import proposals

    assert next(iter(proposals("حجز ٣ مقالات خلال ٤٨ ساعة")))[1] == 48
    text = "حجز ٣ مقالات خلال ٤٨ ساعة (٤ آلاف بايت)\nحجز المهام الخاصة منفصل عن المقالات الجديدة\nحجز مهمتين\nنفذ المهمة الخاصة خلال ٤ أيام"
    assert {k: v for k, v, _ in proposals(text)} == {
        "new": 3,
        "development": 2,
        "expires_new": 48,
        "expires_development": 96,
        "min_bytes": 4000,
    }
    assert Policy.objects.count() == 0


def test_changed_visibility(setup):
    from contests.management.commands.verify_history import inspect

    c, _ = setup
    s, w = sync(c)
    w.pages.return_value = [
        {"pages": [{"revisions": [{"revid": 1, "sha1hidden": True}, {"revid": 2}]}]}
    ]
    assert inspect(c, w) == 1 and not s.history.exists() and not c.records.exists()


def test_block_participant_config(setup, client):
    from contests.parsing import key

    c, _ = setup
    Person.objects.create(contest=c, key=key("Admin"), name="Admin")
    assert client.post(f"/c/{c.pk}/control/", {"op": "queued"}).status_code == 403


def test_warning_requires_confirmation(setup):
    c, u = setup
    c.status = "active"
    c.synced = now()
    c.quality = {"issues": 0}
    c.save()
    Record.objects.create(
        contest=c, key="ep", category="episode", participant="Ada", state="pending", at=now()
    )
    with pytest.raises(PermissionDenied):
        decide(c, u, "ep", "warning", "manual")
    decide(c, u, "ep", "confirmed", "checked")
    decide(c, u, "ep", "warning", "manual")
    assert Decision.objects.count() == 2 and c.records.count() == 1


def test_incomplete_never_confirmed(setup):
    c, u = setup
    c.status = "active"
    c.synced = now()
    c.quality = {"issues": 1}
    c.save()
    Record.objects.create(
        contest=c, key="ep", category="episode", participant="Ada", state="pending", at=now()
    )
    with pytest.raises(PermissionDenied):
        decide(c, u, "ep", "confirmed", "checked")


def test_confirmed_missing_page_drops_old_rows(setup):
    c, _ = setup
    s, w = sync(c)
    w.revisions.side_effect = Unavailable("Page unavailable")
    run(c, w)
    assert not s.history.exists() and not c.records.exists()
    assert c.coverage == "partial"


def test_unrelated_reviewer_denied(setup, client):
    c, user = setup
    Membership.objects.filter(user=user).update(role="reviewer")
    d = Contest.objects.create(
        name="Other",
        roots=["Wikipedia:Other"],
        rules_title="Wikipedia:Other",
        host=c.host,
        start=c.start,
        end=c.end,
    )
    assert client.get(f"/c/{d.pk}/episode/").status_code == 404
    assert client.get(f"/export/{d.pk}/reservation.csv").status_code == 404


def test_great_contest_draft_hold(setup, client, monkeypatch):
    from django.core.management import call_command

    from contests.presets import ROOT, RULES

    c, _ = setup
    c.host = "ar.wikipedia.org"
    c.roots = [ROOT]
    c.rules_title = RULES
    c.save()
    assert c.simulation_only
    for op in ("active", "queued", "archived", "appeals"):
        assert client.post(f"/c/{c.pk}/control/", {"op": op}).status_code == 403
    for cfg in ({"combined": 3}, {"new": 3, "development": 2}):
        url = f"/c/{c.pk}/rules/"
        assert client.post(url, cfg).status_code == 200
        assert (
            client.post(url, dict(cfg, save="1", confirm="on", evidence="test")).status_code == 403
        )
    c.refresh_from_db()
    assert not c.policys.exists() and c.status == "draft"
    fake = MagicMock()
    monkeypatch.setattr("contests.management.commands.sync.run", fake)
    call_command("sync")
    Contest.objects.filter(pk=c.pk).update(status="active")
    call_command("sync")
    fake.assert_not_called()


def test_one_time_handoff(setup):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    c, u = setup
    c.memberships.all().delete()
    with pytest.raises(CommandError):
        call_command("assign_draft_owner", c.pk, subject="1", name="Someone")
    call_command("assign_draft_owner", c.pk, subject="1", name="Admin")
    assert c.memberships.get().user == u and c.audits.count() == 1
    with pytest.raises(CommandError):
        call_command("assign_draft_owner", c.pk, subject="1", name="Admin")
