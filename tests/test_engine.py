from datetime import timedelta

import pytest

from contests.engine import checked, delta, replay
from contests.parsing import extract, identity, normalize, number, signed
from contests.presets import DEVELOPMENT, NEW, REGISTER
from contests.wiki import iso, stamp

T = stamp("2026-12-10T00:00:00Z")


def row(a="A", u="Ada", s="active"):
    return {"user": u, "article": a, "state": s}


def ch(i, at, after, before=(), kind="new", **kwargs):
    return dict(
        at=T + timedelta(hours=at),
        rid=at * 100 + i,
        page=i,
        kind=kind,
        delta=delta(before, after),
        **kwargs,
    )


def rule(n=3, version=1, h=0, **kwargs):
    return {
        "config": {"global": n, **kwargs},
        "version": version,
        "effective": T + timedelta(hours=h),
    }


def play(events, policies=None, **kwargs):
    return replay(
        events, policies if policies is not None else [rule()], T, T + timedelta(hours=48), **kwargs
    )


def build(n):
    return [row(str(i)) for i in range(n)]


@pytest.mark.parametrize(
    "new,dev", [(0, 3), (3, 0), (2, 1), (1, 2), (2, 2), (3, 2), (4, 0), (0, 0), (10, 10)]
)
def test_combined(new, dev):
    ev = [
        ch(i + 1, i, [row(str(i))], kind="new" if i < new else "development")
        for i in range(new + dev)
    ]
    x = play(ev)
    assert bool(x["episodes"]) == (new + dev > 3)
    if ev:
        assert x["people"]["Ada"]["active"] == new + dev
    if x["episodes"]:
        assert x["episodes"][0]["peak"] == new + dev


def test_stateful_history_revert():
    values = [3, 4, 5, 4, 3, 4, 3]
    ev = [ch(1, i, build(n), build(values[i - 1]) if i else []) for i, n in enumerate(values)]
    x = play(ev[::-1])
    assert len(x["episodes"]) == 2
    assert [e["duration"] for e in x["episodes"]] == [10800, 3600]
    assert x["episodes"][0]["excess"] == 2 and x["people"]["Ada"]["active"] == 3
    assert play(ev) == x
    assert x["episodes"][0]["trigger"] == [101]


def test_coalesced_transfer():
    x = play([ch(1, 1, build(3)), ch(2, 2, [row("2")]), ch(1, 2, build(2), build(3))])
    assert not x["episodes"] and x["people"]["Ada"]["active"] == 3
    assert any(i["issue"] == "same-second ordering" for i in x["issues"])


def test_ownership():
    x = play([ch(1, 1, [row()]), ch(1, 2, [row(u="Ben")], [row()])])
    assert x["people"]["Ada"]["active"] == 0 and x["people"]["Ben"]["active"] == 1


def test_duplication():
    x = play([ch(1, 1, build(3)), ch(2, 1, build(3))])
    assert x["people"]["Ada"]["active"] == 3 and x["duplicates"] == 3


def test_identity_alias():
    x = play([ch(1, 1, [row("Before"), row("After")])], aliases={"Before": 120, "After": 120})
    assert x["people"]["Ada"]["active"] == 1


def test_unproven_identity():
    assert play([ch(1, 1, [row("Before"), row("After")])])["people"]["Ada"]["active"] == 2


@pytest.mark.parametrize(
    "s", ["completed", "cancelled", "released", "ambiguous", "pending", "invalid"]
)
def test_inactive(s):
    assert play([ch(1, 1, [row(s=s)])])["people"]["Ada"]["active"] == 0


@pytest.mark.parametrize("release,active", [(False, 4), (True, 0)])
def test_expires(release, active):
    x = play([ch(1, 1, build(4))], [rule(expires=1, release=release)])
    assert x["people"]["Ada"]["active"] == active and x["reservations"][0]["state"] == "expired"
    assert x["episodes"][0]["duration"] == 3600 if release else x["episodes"][0]["end"] is None


def test_versions():
    x = play([ch(1, 1, build(4))], [rule(), rule(4, 2, 2), rule(2, 3, 3)])
    assert [e["version"] for e in x["episodes"]] == [1, 3]
    assert x["episodes"][0]["duration"] == 3600


def test_split_policy():
    x = play(
        [ch(1, 1, build(3)), ch(2, 2, [row("A"), row("B")], kind="development")],
        [rule(0, new=3, development=2)],
    )
    assert not x["episodes"]


def test_scope():
    x = play([ch(1, 1, build(3), section="sports")], [rule(sections={"sports": 1}, new=2)])
    assert {e["scope"] for e in x["episodes"]} == {"new", "section:sports"}


def test_registration():
    x = play([ch(1, 1, [row("", s="registered")], kind="registration")])
    assert x["people"]["Ada"]["registered"] and x["people"]["Ada"]["active"] == 0


def test_gaps():
    assert play([ch(1, 1, build(1), gap="suppression")])["gaps"]


def test_empty_policy_never_confirms():
    assert not play([ch(1, 1, build(9))], [])["episodes"]


@pytest.mark.parametrize(
    "cfg",
    [
        {},
        {"global": -1},
        {"global": True},
        {"global": 0},
        {"global": "eval(x)"},
        {"code": "1"},
        {"sections": {"x": -1}},
    ],
)
def test_invalid_rule(cfg):
    with pytest.raises(ValueError):
        checked(cfg)


def test_completion_evidence_survives_subsequent_edits():
    facts = {
        "A": {
            "points": [
                {
                    "at": iso(T + timedelta(hours=i + 1)),
                    "rid": i + 1,
                    "parent": i,
                    "size": sz,
                    "actor": actor,
                }
                for i, (sz, actor) in enumerate([(12, "Ada"), (4500, "Ada"), (4800, "Bot")])
            ]
        }
    }
    ev = [ch(1, 0, [row(s="pending")], min_bytes=4000)]
    x = play(ev, facts=facts)
    assert x["reservations"][0]["completion_rid"] == 2
    assert [e["count"] for e in x["events"]] == [1, 0]
    assert play(ev)["reservations"][0]["state"] == "pending"
    facts["A"]["points"][1]["actor"] = "Bot"
    assert play(ev, facts=facts)["reservations"][0]["state"] == "pending"


def test_arabic_sample():
    s = "{{تقدم تطوير مقالة مشروع ويكي/صف|المقالة=مقالة|المستخدم=اسم_المشارك|الهدف=4}}"
    assert extract(s, NEW, "new")[0]["state"] == "pending"
    assert extract(s.replace("اسم_المشارك", "؟؟"), NEW, "new") == []
    assert extract(s.replace("اسم_المشارك", "؟اسم"), NEW, "new")[0]["issue"]


def test_dupe_registration():
    s = "{{وب: مسابقة ويكيبيديا العربية الكبرى/مشارك|المستخدم=اسم|الحالة=مقبول}}"
    x = extract(s + "\n" + s, REGISTER, "registration")
    assert len(x) == 1 and x[0]["state"] == "registered" and x[0]["repeated"] == 1
    y = extract(s + "\n" + s.replace("مقبول", "مرفوض"), REGISTER, "registration")
    assert y[0]["issue"] == "conflicting registration"


@pytest.mark.parametrize(
    "marker,state",
    [
        ("تم", "completed"),
        ("نفذ", "completed"),
        ("ينفذ", "active"),
        ("إلغاء", "cancelled"),
        ("expired", "expired"),
        ("other", "ambiguous"),
    ],
)
def test_table(marker, state):
    text = (
        "{|\n|-\n| 1 || [[Title|Text]] || A || B || C || D || {{مس|اسم}}\n || {{"
        + marker
        + "}}\n|}"
    )
    x = extract(text, DEVELOPMENT, "development")[0]
    assert (x["article"], x["state"], x["user"]) == ("Title", state, "اسم")


@pytest.mark.parametrize(
    "link",
    [
        "User:alex",
        "User talk:Alex",
        "مستخدم:Alex",
        "Special:Contributions/Alex",
        "نقاش المستخدم:Alex",
        "خاص:مساهمات/Alex",
    ],
)
def test_list(link):
    r = extract(f"** [[Red link]] [[{link}|sig]] 11:30, 1 December 2026", {}, "new")[0]
    assert (r["user"], r["article"], r["signed"]) == ("Alex", "Red link", "2026-12-01T11:30:00Z")


def test_unknown():
    assert extract("mystery", {}, "new")[0]["issue"]
    assert extract("* [[x]] [[y]] [[User:A]]", {}, "new")[0]["issue"]


def test_normalization():
    assert normalize("  a_b \u202c") == "A b"
    assert identity("A", 1) == identity("B", 1)
    assert identity("aB") != identity("ab") and identity("A", 1) != identity("A", 2)
    assert number("۱۲٣") == "123"
    assert signed("١٣:٠٤، ١٢ ديسمبر ٢٠٢٦") == "2026-12-12T13:04:00Z"
