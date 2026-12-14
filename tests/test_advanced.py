"""Synthetic histories, never current page lengths or personal data."""

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from contests import criteria, history
from contests.engine import checked, delta, replay
from contests.proposals import proposals
from contests.wiki import iso


def at(t):
    return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=t)


def rule(metric="net_bytes", amount=5000, **kw):
    return dict(
        {
            "scope": "contest",
            "target": "",
            "logic": "all",
            "hours": 0,
            "expire_release": False,
            "auto": True,
            "conditions": [{"metric": metric, "threshold": amount}],
            "evidence": "Example",
        },
        **kw,
    )


def policy(*plans, effective=0, version=1, **kw):
    return {"version": version, "effective": at(effective), "config": {"plans": list(plans), **kw}}


def book(t=10, title="A", kind="development", section="Main", state="active", page=1):
    return {
        "at": at(t),
        "page": page,
        "rid": 100 + t,
        "kind": kind,
        "section": section,
        "delta": delta([], [{"user": "Ada", "article": title, "state": state}]),
    }


def point(i, t, size, user="Ada", **kw):
    return dict(
        {
            "rid": i,
            "parent": i - 1,
            "at": iso(at(t)),
            "size": size,
            "actor": user,
            "actor_id": 7 if user == "Ada" else 9,
            "bot": False,
            "sha1": str(i),
        },
        **kw,
    )


def existing(*points):
    return {
        "baseline": point(1, 1, 20000, "Other", words=100, refs=["old"]),
        "points": list(points),
        "through": iso(at(10000)),
    }


def new(*points):
    return {"points": list(points), "through": iso(at(10000)), "vacant": not points}


def run(plan, facts, end=90, changes=None, **kw):
    return replay(changes or [book()], [policy(plan)], at(0), at(end), {"A": facts}, **kw)[
        "reservations"
    ][0]


@pytest.mark.parametrize("n", [1000, 4000, 10000, 20000])
def test_creation_thresholds(n):
    f = new(point(1, 20, n - 1), point(2, 40, n))
    r = rule("total_bytes", n)
    assert run(r, f, 30, [book(kind="new")])["state"] == "active"
    x = run(r, f, 40, [book(kind="new")])
    assert (x["completion_at"], x["completion_rid"], x["state"]) == (iso(at(40)), 2, "completed")


def test_signed_net_distinguishes_all_growth():
    f = existing(
        point(2, 20, 23000),
        point(3, 30, 25000, "Other"),
        point(4, 40, 26000, "Robot", bot=True),
        point(5, 50, 28000),
    )
    x = run(rule(), f, 40)
    assert (x["original_size"], x["baseline_rid"], x["baseline_at"]) == (20000, 1, iso(at(1)))
    assert (x["participant_net"], x["other_bytes"], x["bot_bytes"], x["observed_size"]) == (
        3000,
        2000,
        1000,
        26000,
    )
    assert x["state"] == "active" and x["checks"][0]["remaining"] == 2000
    assert run(rule("added_bytes"), f)["completion_at"] == iso(at(30))
    assert run(rule(), f)["completion_at"] == iso(at(50))
    assert run(rule(), f)["eligible_bytes"] == 5000


def test_negative_and_later_undo():
    f = existing(
        point(2, 20, 23000),
        point(3, 25, 22000),
        point(4, 30, 25000),
        point(5, 35, 20000, "Other", sha1="1"),
    )
    assert run(rule(), f, 25)["participant_net"] == 2000
    r = run(rule(), f)
    assert r["review_required"] and r["completion_at"] == iso(at(30))
    assert criteria.score({"scoring": {"fixed_development": 5}}, r) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"hidden": True},
        {"parent": 999},
        {"revert": True},
        {"bot": None},
        {"actor_id": 0},
        {"redirect": True},
        {"at": iso(at(10))},
        {"sha1": "1", "revert": True},
    ],
)
def test_uncertain_evidence(bad):
    r = run(rule(), existing(point(2, 20, 27000, **bad)))
    assert r["state"] == "pending" and "completion_at" not in r


@pytest.mark.parametrize(
    "f",
    [
        {},
        new(),
        dict(existing(), gap=True),
        dict(existing(), uncertain=True),
        dict(existing(), building=True),
        dict(existing(), through=iso(at(15))),
    ],
)
def test_missing_or_stale(f):
    assert run(rule(), f)["state"] == "pending"


@pytest.mark.parametrize(
    "metric,target",
    [("percent_growth", 50), ("words", 200), ("added_words", 100), ("references", 2)],
)
def test_document_based(metric, target):
    f = existing(
        point(2, 20, 29999, words=199, refs=["old", "r"]),
        point(3, 40, 30000, words=200, refs=["r", "s", "s"]),
    )
    assert run(rule(metric, target), f)["completion_at"] == iso(at(40))


def test_logic_and_marker():
    terms = [{"metric": "net_bytes", "threshold": 5000}, {"metric": "marker", "threshold": 1}]
    changes = [book(), book(30, state="completed")]
    f = existing(point(2, 20, 25000))
    assert run(rule(conditions=terms), f, changes=changes)["completion_at"] == iso(at(30))
    assert run(rule(conditions=terms, logic="any"), f, changes=changes)["completion_at"] == iso(
        at(20)
    )
    assert run(rule(conditions=terms), {}, changes=changes)["state"] == "pending"
    assert run(rule(conditions=terms, logic="any"), {}, changes=changes)["state"] == "completed"


def test_held_slot_and_manual_proof_scoped_to_booking():
    r = rule("manual", 1, auto=False)
    sig = run(r, {})["proof_key"]
    decisions = [
        {"user": "Ada", "key": sig, "action": "manual", "at": at(20)},
        {"user": "Ada", "key": sig, "action": "unlock", "at": at(50)},
    ]
    x = replay([book()], [policy(r, development=1)], at(0), at(35), confirmations=decisions)
    assert x["reservations"][0]["state"] == "held" and x["people"]["Ada"]["active"] == 1
    assert run(r, {}, confirmations=decisions)["completion_at"] == iso(at(20))
    assert run(r, {}, changes=[book(15)], confirmations=decisions)["state"] == "active"


def test_fourth_and_replacement_and_private():
    changes = [book(i, t, "new") for i, t in enumerate("ABCD", 10)]
    policy1 = policy(rule("total_bytes", 4000), new=3)

    def calc(t, private=False):
        facts = {a: new() for a in "ABCD"}
        facts["A"] = new(point(1, t, 4000))
        return replay(changes, [policy1], at(0), at(60), facts, private=private)

    result = calc(30)
    (e,) = result["episodes"]
    assert (e["start"], e["end"], e["peak"]) == (iso(at(13)), iso(at(30)), 4)
    assert e["items"][0]["rule"]["conditions"][0]["threshold"] == 4000
    assert result["people"]["Ada"]["active"] == 3
    assert not calc(11)["episodes"] and not calc(30, True)["episodes"]


def test_scopes_pools_and_expiry():
    policies = [
        policy(
            rule("manual", 1),
            rule("added_bytes", 1000, scope="type", target="development"),
            rule("added_bytes", 10000, scope="section", target="Big"),
            rule("added_bytes", 20000, scope="article", target="C", hours=1, expire_release=True),
            pools=[{"name": "Both", "sections": ["Main", "Big"], "limit": 1}],
            sections={"Big": 1},
            development=2,
        )
    ]
    ch = [
        book(),
        book(11, "B", section="Big", page=2),
        book(12, "C", section="Big", page=2),
        book(13, "D", "custom", "Else", page=3),
    ]
    facts = {t: existing(point(2, 20, 25000)) for t in "ABC"}
    x = replay(ch, policies, at(0), at(4000), facts)
    assert [r["rule"]["scope"] for r in x["reservations"]] == [
        "type",
        "section",
        "article",
        "contest",
    ]
    assert [r["state"] for r in x["reservations"]] == ["completed", "active", "released", "active"]
    assert {e["scope"] for e in x["episodes"]} == {"development", "section:Big", "pool:Both"}
    assert x["people"]["Ada"]["active"] == 2


def test_policy_change_no_retroactivity():
    initial = policy(rule())
    update = policy(rule("net_bytes", 1000), effective=30, version=2)
    final = policy(rule("net_bytes", 10000), effective=40, version=3)
    x = replay(
        [book()], [initial, update, final], at(0), at(80), {"A": existing(point(2, 20, 21500))}
    )
    (r,) = x["reservations"]
    assert (r["completion_at"], r["state"], r["rule_version"]) == (iso(at(30)), "completed", 2)


def test_cancel_and_rebook_uses_new_baseline():
    x = run(
        rule(),
        existing(point(2, 20, 24000), point(3, 45, 25500)),
        changes=[book(), book(25, state="cancelled"), book(30)],
    )
    assert x["baseline_rid"] == 2 and x["participant_net"] == 1500 and x["state"] == "active"


@pytest.mark.parametrize(
    "invalid",
    [
        {"plans": [rule(amount=-1)]},
        {"plans": [rule(metric="bad")]},
        {"plans": [rule(), rule()]},
        {"plans": [rule(evidence="")]},
        {"pools": [{"name": "bad", "sections": ["A", "A"], "limit": 1}]},
        {"new": 3, "scoring": {"range_start": 5, "range_end": 1}},
        {"new": 3, "scoring": {"step_bytes": 100}},
    ],
)
def test_reject_unsafe_config(invalid):
    with pytest.raises(ValueError):
        checked(invalid)


@pytest.mark.parametrize(
    "text,expect",
    [
        (
            "Reserve 3 articles within 2 days. Add at least 5,000 bytes. 2 points per 1,000 bytes excluding bots.",
            {
                "combined": 3,
                "expires": 48,
                "added_bytes": 5000,
                "score_step": "2 / 1000 B",
                "exclude_bots": 1,
            },
        ),
        (
            "زيادة ٥٠٪ مع إضافة ٣ مراجع خلال ٢٤ ساعة",
            {"percent_growth": 50, "references": 3, "expires": 24},
        ),
        ("Ajouter 300 mots et validation manuelle", {"added_words": 300, "manual": 1}),
        ("minimum 1 500 octets\nmark as complete", {"min_bytes": 1500, "marker": 1}),
    ],
)
def test_discovery(text, expect):
    assert {k: v for k, v, _ in proposals(text)} == expect


def test_text_metrics():
    a = history.text_metrics(
        "Hello world <ref>https://example.org/a</ref> <ref>New title https://example.org/a</ref>"
    )
    assert a["words"] == 2 and len(a["refs"]) == 1
    assert "refs" not in history.text_metrics('<ref name="absent"/>')
    assert "refs" not in history.text_metrics("foo <ref>unclosed")
    assert "words" not in history.text_metrics("一二三")
    assert history.text_metrics("أهلاً بالمشاركين")["words"] == 2
    assert history.text_metrics(None) == {}


def api(i, t, size):
    return {
        "revid": i,
        "parentid": i - 1,
        "timestamp": iso(at(t)),
        "size": size,
        "userid": 7,
        "user": "Ada",
        "tags": ["mw-reverted"],
    }


def page(*rows, **kw):
    return dict(
        query={"pages": [{"pageid": 9, "title": "A", "ns": 0, "revisions": list(rows)}]}, **kw
    )


def test_bounded_history_reuse_and_gap():
    w = MagicMock(host="en.wikipedia.org")
    w.pages.return_value = []
    logs = {"query": {"logevents": []}}
    base = page(api(1, 2, 20000))
    tail = page(api(3, 30, 26000))
    w.get.side_effect = [
        base,
        logs,
        page(api(2, 20, 22000), **{"continue": {"rvcontinue": "cursor"}}),
        tail,
        base,
        logs,
        tail,
        base,
        logs,
        page(api(5, 40, 27000)),
    ]
    need = {"start": at(10), "text": False}
    one = history.read(w, "A", need, at(50))
    assert one["building"] and w.get.call_args_list[0].kwargs["rvstart"] == iso(at(9))
    two = history.read(w, "A", need, at(50), one)
    assert w.get.call_args.kwargs["rvcontinue"] == "cursor"
    assert len(two["points"]) == 2 and not two["points"][0]["revert"]
    assert history.covers(two, need) and not history.covers(two, dict(need, text=True))
    three = history.read(w, "A", need, at(55), two)
    assert w.get.call_args.kwargs["rvstartid"] == 3 and three["points"] == two["points"]
    assert history.read(w, "A", need, at(60), three)["gap"]


def test_score_fixed_plus_full_steps_in_range_with_quality_and_cap():
    scoring = {
        "fixed_development": 4,
        "step_bytes": 1000,
        "step_points": 2,
        "range_start": 1000,
        "range_end": 4500,
        "max_points": 12,
        "quality_max": 3,
    }
    x = replay(
        [book()],
        [policy(rule(), scoring=scoring)],
        at(0),
        at(80),
        {"A": existing(point(2, 20, 25000), point(3, 30, 31000))},
    )
    (r,) = x["reservations"]
    assert r["score_range"] == [10, 12] and r["eligible_bytes"] == 5000
    assert [p["change"] for p in r["recent_edits"]] == [5000, 6000]
    assert criteria.score({"scoring": scoring}, r) is None
    assert criteria.score({"scoring": scoring}, r, 1) == 11
    assert criteria.score({"scoring": scoring}, r, 3) == 12


def test_expiration_does_not_credit_late_contribution():
    plan = rule(hours=1, expire_release=True)
    x = run(plan, existing(point(2, 3900, 25000)), 4000)
    assert x["state"] == "released" and x["expired_release_at"] == iso(at(3610))
    assert "completion_at" not in x


def test_unknown_interval_stays_in_evidence_after_release():
    x = run(rule(), {}, changes=[book(), book(30, state="cancelled")])
    assert x["uncertain_periods"] == [
        {"start": iso(at(10)), "end": iso(at(30)), "reason": "unchecked"}
    ]


def test_fresh_marker_can_satisfy_manual_alternative_without_fake_bytes():
    x = run(rule("marker", 1), {}, changes=[book(kind="custom", state="completed")])
    assert x["state"] == "completed" and x["eligible_bytes"] is None and x["observed_size"] is None


@pytest.mark.parametrize("change", ["delete", "move", "import", "merge"])
def test_log_boundaries_fail_closed(change):
    w = MagicMock()
    w.get.side_effect = [page(api(1, 1, 20000)), {"query": {"logevents": [{"type": change}]}}]
    f = history.read(w, "A", {"start": at(10), "text": False}, at(90))
    assert f["uncertain"] and run(rule(), f)["state"] == "pending"


def test_policy_removal_clears_stale_controls_and_proof():
    x = replay(
        [book()],
        [
            policy(rule("manual", 1)),
            {"version": 2, "effective": at(50), "config": {"development": 2}},
        ],
        at(0),
        at(80),
    )
    (r,) = x["reservations"]
    assert r["state"] == "active" and "rule" not in r and "proof_key" not in r


def test_same_timestamp_different_source_revision_cannot_reuse_proof():
    plan = rule("manual", 1)
    sig = run(plan, {})["proof_key"]
    changed = book()
    changed["rid"] += 1
    assert run(plan, {}, changes=[changed])["proof_key"] != sig
