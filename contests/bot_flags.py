"""Public edit flags. Missing recent-change rows never prove that an edit was human."""

import json
from pathlib import Path

from django.conf import settings

from .parsing import key
from .wiki import iso


def fingerprint(host, pid, p):
    return key(host, pid, p["rid"], p["parent"], p["at"], p["size"])


def match(rc, pid, p):
    return (
        type(rc.get("bot")) is bool
        and (
            rc.get("pageid"),
            rc.get("revid"),
            rc.get("old_revid"),
            rc.get("timestamp"),
            rc.get("newlen"),
        )
        == (pid, p["rid"], p["parent"], p["at"], p["size"])
        and not {"suppressed", "userhidden", "texthidden"}.intersection(rc)
    )


def changes(wiki, start, end, **kw):
    return wiki.pages(
        list="recentchanges",
        rcprop="ids|flags|timestamp|sizes",
        rcdir="newer",
        rcstart=iso(start),
        rcend=iso(end),
        rclimit=500,
        rctype="edit|new",
        **kw,
    )


def lookup(wiki, f, start, end, old=None):
    points = f.get("points", [])
    if not points or f.get("gap") or f.get("prior_rid"):
        return
    pid = f["pageid"]
    known = {
        fingerprint(wiki.host, old.get("pageid"), p): p["bot"]
        for p in (old or {}).get("points", [])
        if type(p.get("bot")) is bool
    }
    missing = {}
    for p in points:
        flag = known.get(fingerprint(wiki.host, pid, p))
        if flag is None:
            missing[p["rid"]] = p
        else:
            p["bot"] = flag
    if not missing:
        return
    for q in changes(wiki, start, end, rctitle=f["canonical"]):
        for row in q.get("recentchanges", []):
            point = missing.get(row.get("revid"))
            if point and match(row, pid, point):
                point["bot"] = row["bot"]
                del missing[row["revid"]]
        if not missing:
            break


def cache_path(c):
    return Path(settings.DATA) / ("edit-flags-" + key(c.host, c.pk, iso(c.start)) + ".json")


def enrich(c, facts):
    # Read-only overlay for older fixed snapshots. An absent cache means unknown.
    if not c.synced or not c.simulation_only:
        return
    try:
        flags = json.loads(cache_path(c).read_bytes())
    except (OSError, ValueError):
        return
    if not isinstance(flags, dict):
        return
    for f in facts.values():
        for p in f.get("points", []):
            if "bot" not in p:
                value = flags.get(fingerprint(c.host, f.get("pageid"), p))
                if type(value) is bool:
                    p["bot"] = value
