from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from contests.engine import delta, replay
from contests.facts import sizes
from contests.forms import Rules
from contests.parsing import extract
from contests.presets import NEW
from contests.reconcile import resolve_candidates
from contests.wiki import iso, stamp

START = stamp("2026-12-10T00:00:00Z")
END = START + timedelta(days=5)


def change(kind="new", state="pending", hour=0):
    return {
        "page": 1 if kind == "new" else 2,
        "at": START + timedelta(hours=hour),
        "rid": 10,
        "kind": kind,
        "min_bytes": 4000,
        "delta": delta(
            [], [{"article": "A" if kind == "new" else "B", "user": "Ada", "state": state}]
        ),
    }


def test_expiry_overrides():
    data = {
        "combined": 1,
        "expires": 2,
        "expires_new": 48,
        "expires_development": 96,
        "release": "on",
    }
    form = Rules(data)
    assert form.is_valid()
    result = replay(
        [change(state="active"), change("development", "active")],
        [{"config": form.config(), "effective": START, "version": 1}],
        START,
        END,
    )
    assert result["episodes"][0]["duration"] == 48 * 3600
    assert [e["at"] for e in result["events"] if e["action"] == "expired"] == [
        iso(START + timedelta(hours=h)) for h in (48, 96)
    ]
    form = Rules({"combined": 1, "expires": 2, "expires_new": 0})
    assert (
        form.is_valid()
        and "expires_development" not in form.config()
        and form.config()["expires_new"] == 0
    )


@pytest.mark.parametrize(
    "facts,reason,state",
    [
        ({}, "unchecked", "pending"),
        ({"vacant": True, "through": iso(END)}, "awaiting_creation", "active"),
        ({"vacant": True, "through": iso(START)}, "stale_evidence", "pending"),
        ({"missing": True}, "title_history", "pending"),
        ({"prior_rid": 23}, "prior_rid", "pending"),
        ({"invalid": True}, "invalid", "pending"),
        ({"gap": True}, "gap", "pending"),
        ({"redirect": True}, "redirect", "pending"),
    ],
)
def test_reasons(facts, reason, state):
    r = replay([change()], [], START, END, {"A": facts})["reservations"][0]
    assert r["reason"] == reason and r["state"] == state


def test_creation_before_booking_and_actor_ids():
    a = {"actor": "Ada", "actor_id": 4, "size": 5000, "parent": 0, "rid": 1, "at": iso(START)}
    points = [a]
    x = replay([change(hour=1)], [], START, END, {"A": {"points": points}})["reservations"][0]
    assert x["completion_rid"] == 1 and x["reason"] == "before_assignment"
    a["size"] = 1000
    points.append(dict(a, actor_id=3, size=4500, parent=1, rid=2, at=iso(END)))
    x = replay([change()], [], START, END, {"A": {"points": points}})["reservations"][0]
    assert x["state"] == "pending" and x["reason"] == "creator_mismatch"


def test_article_visibility_and_parent_continuity():
    w = MagicMock()
    assert sizes(w, "A|B", START, END)["invalid"]
    w.pages.assert_not_called()
    w.pages.return_value = [{"pages": [{"ns": 2, "pageid": 4}]}]
    assert sizes(w, "User:A", START, END)["invalid"]
    p = {"ns": 0, "title": "A", "pageid": 4}
    w.pages.return_value = [{"pages": [p]}]
    p["missing"] = True
    w.get.return_value = {"query": {"logevents": [{"type": "delete"}]}}
    assert not sizes(w, "A", START, END)["vacant"]
    p.pop("missing")
    r = {
        "revid": 1,
        "parentid": 0,
        "user": "Ada",
        "userid": 4,
        "size": 4000,
        "timestamp": iso(START),
    }
    p["revisions"] = [r, dict(r, revid=2, parentid=91)]
    assert sizes(w, "A", START, END)["gap"]
    p["revisions"] = [dict(r, userhidden=True)]
    assert sizes(w, "A", START, END)["gap"]
    p["revisions"] = [dict(r, parentid=3)]
    w.get.return_value = {
        "query": {
            "pages": [{"revisions": [dict(r, revid=3, timestamp=iso(START - timedelta(hours=1)))]}]
        }
    }
    assert sizes(w, "A", START, END)["prior_rid"] == 3


@pytest.mark.parametrize(
    "raw_exists,editor,author,expected",
    [(False, 4, 4, True), (True, 4, 4, False), (False, 8, 4, False), (False, 4, 7, False)],
)
def test_slot_evidence(raw_exists, editor, author, expected):
    text = "{{تقدم تطوير مقالة مشروع ويكي/صف|المقالة=A|المستخدم=؟Ada}}"
    current = extract(text, NEW, "new")
    w = MagicMock()
    w.get.side_effect = [
        {
            "query": {
                "users": [{"name": "؟Ada", "missing": not raw_exists}, {"name": "Ada", "userid": 4}]
            }
        },
        {
            "query": {
                "pages": [
                    {
                        "pageid": 5,
                        "revisions": [{"userid": editor, "revid": 9, "timestamp": iso(START)}],
                    }
                ]
            }
        },
        {
            "query": {
                "pages": [
                    {
                        "ns": 0,
                        "revisions": [
                            {"userid": author, "revid": 10, "parentid": 0, "timestamp": iso(END)}
                        ],
                    }
                ]
            }
        },
    ]
    resolve_candidates(w, 5, 9, current, [], END)
    assert bool(current[0].get("identity_rid")) == expected
    later = extract(text, NEW, "new")
    resolve_candidates(w, 5, 11, later, current, END)
    assert current == later
    if expected:
        assert later[0]["creation_rid"] == 10
    else:
        assert current[0]["issue"] == "ambiguous participant"
