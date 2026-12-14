"""Private, on-demand comparison. No policies, notices or decisions are written."""

from datetime import timedelta

from django.core.paginator import Paginator
from django.shortcuts import render

from .engine import delta, replay
from .sync import evaluate
from .wiki import stamp


def scenarios(c, prefs):
    ret = {}
    selected = {k: v for k, v in prefs.items() if k in ("global", "new", "development") and v}
    if prefs.get("blueprint") and not c.simulation_only:
        ret["configured"] = prefs["blueprint"]
    elif selected:
        ret["configured"] = selected
    if c.simulation_only or not selected:
        ret.update(separate={"new": 3, "development": 2}, combined={"global": 3})
    return ret


def snapshot(c, config):
    return evaluate(c, c.synced, [{"version": 0, "config": config, "effective": c.start}])


def apply_person(person, result):
    for field, value in result["people"].get(person.name, {}).items():
        setattr(person, field, value)
    return person


def project_reservations(records, result):
    # Overlay the current interpretation only in memory, preserving original row keys.
    index = {(r["user"], r["page"], r["article"]): r for r in result["reservations"]}
    records = list(records)
    for row in records:
        data = index.get((row.participant, row.source_id_number, row.article))
        if data:
            row.data = data
            row.state = data["state"]
    return records


def simulate(c, config):
    if not c.synced:
        return []
    return snapshot(c, config)["episodes"]


def pages(request, c, config):
    if not c.synced:
        return {}
    return paged(request, simulate(c, config))


def filtered(request, episodes):
    if person := request.GET.get("person"):
        episodes = [e for e in episodes if e["user"] == person]
    query = request.GET.get("q", "").strip().casefold()[:120]
    if query:
        episodes = [
            e
            for e in episodes
            if query in e["user"].casefold() or any(query in a.casefold() for a in e["articles"])
        ]
    return episodes


def paged(request, episodes):
    episodes = filtered(request, episodes)
    return {
        "examples": Paginator(episodes, 15).get_page(request.GET.get("page")),
        "number": len(episodes),
        "simpeople": len({e["user"] for e in episodes}),
    }


def demo(request):
    start = stamp("2026-01-01T09:00:00Z")
    changes = []
    previous = {}
    for hour, page, names in [
        (0, 1, ["ألف", "باء", "جيم"]),
        (1, 2, ["دال"]),
        (2, 2, ["دال", "هاء"]),
        (3, 1, ["ألف"]),
        (4, 1, ["ألف", "واو"]),
        (6, 2, []),
    ]:
        rows = [{"user": "مشارك تجريبي", "article": n, "state": "active"} for n in names]
        changes.append(
            {
                "page": page,
                "kind": "development" if page == 2 else "new",
                "rid": hour + 1,
                "at": start + timedelta(hours=hour),
                "delta": delta(previous.get(page, []), rows),
            }
        )
        previous[page] = rows
    separate = request.GET.get("mode") == "separate"
    config = {"new": 3, "development": 2} if separate else {"global": 3}
    result = replay(
        changes,
        [{"version": 0, "config": config, "effective": start}],
        start,
        start + timedelta(hours=7),
    )
    return render(
        request,
        "demo.html",
        {
            "demo": True,
            "separate": separate,
            "events": result["events"],
            "examples": result["episodes"],
            "number": len(result["episodes"]),
        },
    )
