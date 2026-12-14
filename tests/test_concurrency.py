"""Synthetic slot histories. No participant observations or account credentials."""

from datetime import timedelta
from unittest.mock import MagicMock

import pytest
from django.contrib.auth.models import User

from contests import bot_flags
from contests.completion import criterion
from contests.engine import delta, replay
from contests.insights import scenarios
from contests.models import Contest, Identity, Membership, Source
from contests.parsing import key
from contests.presets import DEV, LISTS, ROOT
from contests.sync import evaluate, materialize
from contests.wiki import iso, stamp

START = stamp("2026-12-10T00:00:00Z")


def at(seconds):
    return START + timedelta(seconds=seconds)


def rev(i, when, size, name="Ada", bot=False, uid=None):
    return {
        "at": iso(at(when)),
        "rid": i,
        "parent": i - 1,
        "size": size,
        "actor": name,
        "actor_id": uid if uid is not None else (10 if name == "Ada" else 11),
        "bot": bot,
    }


def booking(when, title, kind="new", status=None, threshold=4000, basis="nonbot"):
    return {
        "page": 100 + ord(title),
        "rid": 10000 + when,
        "at": at(when),
        "kind": kind,
        "basis": basis,
        "min_bytes": threshold,
        "delta": delta(
            [],
            [
                {
                    "user": "Ada",
                    "article": title,
                    "state": status or ("pending" if kind == "new" else "active"),
                }
            ],
        ),
    }


def play(
    points=(), fourth=40, end=100, facts=None, extra=(), threshold=4000, basis="nonbot", status=None
):
    changes = [
        booking(10, "A", status=status, threshold=threshold, basis=basis),
        booking(20, "B"),
        booking(30, "C"),
    ]
    if fourth:
        changes.append(booking(fourth, "D"))
    evidence = {k: {"missing": True, "vacant": True, "through": iso(at(100))} for k in "ABCD"}
    if points:
        evidence["A"] = {"points": list(points), "through": iso(at(100))}
    if facts is not None:
        evidence["A"] = facts
    return replay(
        [*changes, *extra],
        [{"effective": START, "config": {"new": 3, "development": 2}, "version": 0}],
        START,
        at(end),
        evidence,
    )


def counts(r):
    return r["people"]["Ada"]["counts"]


def test_vacant_and_3999_occupy_slots():
    for data in ((), [rev(1, 15, 3999)]):
        r = play(data)
        assert counts(r)["new"] == 4 and counts(r)["completed"] == 0
        (e,) = r["episodes"]
        assert (e["before"], e["start"], e["end"], e["excess"]) == (3, iso(at(40)), None, 1)


def test_replacement_after_threshold_and_unlimited_completed_work():
    r = play([rev(1, 15, 3999), rev(2, 32, 4000)], fourth=None)
    assert counts(r)["new"] == 2 and counts(r)["completed"] == 1
    assert counts(r)["slots"][0]["minimum"] == 1
    next_result = play([rev(1, 15, 3999), rev(2, 32, 4000)])
    assert not next_result["episodes"] and counts(next_result)["new"] == 3
    assert counts(next_result)["slots"][0]["maximum"] == 0


def test_historical_interval_is_not_erased_by_latest_revision():
    points = [rev(1, 11, 3850), rev(2, 51, 4000), rev(3, 65, 7000), rev(4, 70, 60)]
    r = play(points)
    (e,) = r["episodes"]
    assert (e["start"], e["end"], e["duration"], e["peak"]) == (iso(at(40)), iso(at(51)), 11, 4)
    a = next(x for x in e["items"] if x["article"] == "A")
    assert a["outcome_rid"] == 2 and a["outcome_at"] == iso(at(51)) and a["completion_size"] == 4000
    assert play(points, end=50)["episodes"][0]["end"] is None
    assert play(points, end=51)["episodes"][0]["end"] == iso(at(51))
    assert counts(r)["new"] == 3 and counts(r)["completed"] == 1


def test_same_second_has_no_artificial_excess():
    r = play([rev(1, 40, 4000)])
    assert not r["episodes"] and any(i["issue"] == "same-second ordering" for i in r["issues"])


def test_no_bot_credit_and_distinct_net_bytes():
    points = [
        rev(1, 11, 3500),
        rev(2, 16, 4100, "Helper", True),
        rev(3, 18, 4200),
        rev(4, 50, 4650),
    ]
    assert counts(play(points, end=19))["new"] == 1
    r = play(points)
    assert r["episodes"][0]["end"] == iso(at(50))
    a = r["reservations"][0]
    assert (a["completion_size"], a["eligible_bytes"], a["participant_net"]) == (4650, 4050, 4050)
    assert a["completion_rid"] == 4


def test_page_size_and_participant_delta_are_different_rules():
    points = [rev(1, 11, 3000), rev(2, 12, 3800, "Other"), rev(3, 31, 4000), rev(4, 50, 4800)]
    a = play(points)
    assert not a["episodes"] and a["reservations"][0]["participant_net"] == 3200
    assert a["reservations"][0]["eligible_bytes"] == 4000
    b = play(points, basis="participant")
    assert b["episodes"][0]["end"] == iso(at(50))
    assert b["reservations"][0]["eligible_bytes"] == 4000


@pytest.mark.parametrize(
    "ev",
    [
        {},
        {"missing": True},
        {"gap": True},
        {"redirect": True},
        {"prior_rid": 55},
        {"points": [rev(1, 12, 4100, bot=None)]},
        {"points": [rev(1, 12, 4100, uid=0)]},
        {"points": [rev(1, 12, 4100, "Another")]},
        {"points": [rev(1, 12, 3000), rev(2, 13, 5000, "Another")]},
        {"points": [rev(1, 12, 3000), rev(2, 13, 5000, uid=9)]},
        {"points": [rev(1, 12, 3000), rev(3, 13, 5000)]},
        {"points": [rev(1, 9, 4000)]},
    ],
)
def test_uncertainty_never_guarantees_an_available_slot(ev):
    r = play(facts=ev, fourth=None)
    assert counts(r)["new"] == 2 and counts(r)["uncertain_new"] == 1
    slot = counts(r)["slots"][0]
    assert (slot["minimum"], slot["maximum"]) == (0, 1)
    assert not r["episodes"] and not counts(r)["completed"]


def test_lost_evidence_preserves_prior_crossing_with_uncertain_end():
    r = play(facts={"vacant": True, "through": iso(at(52))})
    (e,) = r["episodes"]
    assert e["start"] == iso(at(40)) and e["uncertain_end"]
    assert e["end"] == iso(at(53)) and counts(r)["uncertain_new"] == 1


def test_development_has_independent_markers_and_capacity():
    tasks = [booking(i, t, kind="development") for i, t in enumerate("XYZ", 42)]
    r = play(fourth=None, extra=tasks[:2])
    assert not r["episodes"] and [s["used"] for s in counts(r)["slots"]] == [3, 2]
    complete = booking(55, "X", kind="development", status="completed")
    r = play(fourth=None, extra=[*tasks, complete])
    (e,) = r["episodes"]
    assert (e["scope"], e["limit"], e["duration"]) == ("development", 2, 11)
    assert (
        counts(r)["development"] == 2
        and counts(r)["new"] == 3
        and counts(r)["completed_development"] == 1
    )


def test_other_contests_and_markers_cannot_bypass_threshold():
    points = [rev(1, 15, 4200), rev(2, 46, 5200)]
    assert not play(points, threshold=4200)["episodes"]
    assert play(points, threshold=5200, status="completed")["episodes"][0]["end"] == iso(at(46))
    c = Contest(host="ar.wikipedia.org", roots=[ROOT])
    assert criterion(c, Source(kind="new", parser={"min_bytes": 1, "basis": "total"})) == (
        4000,
        "nonbot",
    )
    assert criterion(c, Source(kind="development", parser={"min_bytes": 4000}))[0] == 0
    assert set(scenarios(c, {})) == {"combined", "separate"}


def test_edit_flags_require_exact_metadata_and_survive_retention():
    wiki = MagicMock(host="ar.wikipedia.org")
    data = {"pageid": 20, "canonical": "Sample", "points": [rev(1, 15, 4200), rev(2, 26, 5000)]}
    for p in data["points"]:
        del p["bot"]
    row = {
        "pageid": 20,
        "revid": 1,
        "timestamp": iso(at(15)),
        "newlen": 4200,
        "old_revid": 0,
        "bot": False,
    }
    wiki.pages.return_value = [{"recentchanges": [row, dict(row, revid=2, newlen=9999)]}]
    bot_flags.lookup(wiki, data, START, at(100))
    assert data["points"][0]["bot"] is False and "bot" not in data["points"][1]
    old = {"pageid": 20, "points": [dict(data["points"][0])]}
    del data["points"][0]["bot"]
    wiki.pages.return_value = []
    bot_flags.lookup(wiki, data, START, at(100), old)
    assert data["points"][0]["bot"] is False


@pytest.mark.django_db
def test_private_count_display_and_export(client):
    owner = User.objects.create_user("owner")
    Identity.objects.create(user=owner, name="Organizer", subject="800")
    client.force_login(owner)
    c = Contest.objects.create(
        name="Example",
        host="ar.wikipedia.org",
        roots=[ROOT],
        rules_title=ROOT,
        start=START,
        end=at(200),
    )
    Membership.objects.create(user=owner, contest=c, role="owner")
    for i, title in enumerate("ABCD"):
        ch = booking((i + 1) * 10, title)
        s = c.sources.create(title=LISTS[i], kind="new", pageid=ch["page"], checked=at(100))
        s.history.create(rid=ch["rid"], parent=0, at=ch["at"], delta=ch["delta"])
        f = {"points": [rev(1, 45, 4000)]} if i == 0 else {"vacant": True}
        c.articles.create(key=key(title), title=title, facts=f, checked=at(100))
    c.sources.create(title=DEV, kind="development", pageid=600, checked=at(100))
    materialize(c, evaluate(c, at(100), []), at(100))
    profile = client.get(f"/c/{c.pk}/profile/?person=Ada&scenario=separate")
    assert profile.status_code == 200
    assert profile.context["person"].episodes == 1
    assert profile.context["person"].counts["slots"][1]["minimum"] == 2
    assert "أماكن متاحة" in profile.content.decode() and b"4000 B" in profile.content
    data = client.get(f"/api/v1/{c.pk}/people/?scenario=separate").json()
    p = data["rows"][0]
    assert (p["active"], p["counts"]["completed"], p["episodes"]) == (3, 1, 1)
    assert data["meta"]["private_simulation"] and not c.records.filter(category="episode").exists()
    assert not c.policys.exists() and c.status == "draft"
    assert client.post(f"/c/{c.pk}/control/", {"op": "active"}).status_code == 403
    c.memberships.update(role="reviewer")
    assert client.get(f"/api/v1/{c.pk}/people/?scenario=separate").status_code == 403


def test_deletion_after_bot_growth_keeps_adjustment_uncertain():
    ev = [rev(1, 11, 3900), rev(2, 16, 4400, "Helper", True), rev(3, 19, 4100), rev(4, 31, 4300)]
    result = play(ev, fourth=None)
    assert counts(result)["uncertain_new"] == 1
    assert result["reservations"][0]["reason"] == "bot_unverified"


def test_unknown_development_marker_bounds_capacity():
    from contests.parsing import extract

    parsed = extract("* [[Task]] [[User:Ada]]", {"mode": "list", "min_bytes": 4000}, "development")
    assert parsed[0]["state"] == "active"
    ch = booking(12, "X", kind="development")
    ch["delta"] = delta(
        [], [{"issue": "unknown status", "article": "X", "user": "Ada", "state": "ambiguous"}]
    )
    slots = counts(play(extra=[ch]))["slots"]
    assert slots[1]["minimum"] == 1 and slots[1]["maximum"] == 2


def test_repeated_row_after_completion_keeps_original_proof():
    r = play([rev(1, 14, 4000)], extra=[booking(53, "A")])
    a = r["reservations"][0]
    assert a["created"] == iso(at(10)) and a["state"] == "completed" and not r["episodes"]


@pytest.mark.django_db
def test_web_threshold_configuration_round_trip(client):
    u = User.objects.create_user("organizer")
    Identity.objects.create(user=u, name="Organizer", subject="599")
    client.force_login(u)
    assert (
        client.post(
            "/analyze/",
            {
                "homepage": "https://en.wikipedia.org/wiki/Wikipedia:Example",
                "new": 4,
                "min_bytes": 5300,
                "basis": "participant",
            },
        ).status_code
        == 302
    )
    c = Contest.objects.get()
    assert criterion(c, Source(kind="new", parser={})) == (5300, "participant")
    assert criterion(c, Source(kind="new", parser={"min_bytes": 6100})) == (6100, "participant")
    assert criterion(c, Source(kind="development", parser={"min_bytes": 999})) == (0, "total")
    config = client.get(f"/c/{c.pk}/configuration/").json()
    assert config["preferences"]["basis"] == "participant"
    from contests.quick import validate

    config["preferences"]["basis"] = "unrecognized"
    with pytest.raises(ValueError):
        validate(config)
