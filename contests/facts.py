"""Public revision metadata only. Never infer authorship from the current page size."""

import re

from .parsing import normalize
from .wiki import iso, stamp


def vacant(wiki, title, start, end):
    # A missing title may have been moved or deleted. Look past the cutoff too.
    reply = wiki.get(
        list="logevents",
        letitle=title,
        ledir="newer",
        lestart=iso(start),
        lelimit=1,
        leprop="ids|type|timestamp",
    )
    return not reply.get("warnings") and reply["query"].get("logevents") == []


def sizes(wiki, title, start, end):
    result = {"title": title, "points": [], "through": iso(end)}
    if not title or len(title) > 255 or re.search(r"[\x00-\x1f|#<>\[\]{}]", title):
        return dict(result, invalid=True)
    for q in wiki.pages(
        titles=title,
        prop="revisions|info",
        rvdir="newer",
        rvstart=iso(start),
        rvend=iso(end),
        rvlimit=500,
        rvprop="ids|timestamp|user|userid|size",
    ):
        if len(q.get("pages", [])) != 1:
            return dict(result, invalid=True)
        page = q["pages"][0]
        if page.get("invalid") or page.get("ns", 0) != 0:
            return dict(result, invalid=True)
        if page.get("missing"):
            return dict(result, missing=True, vacant=vacant(wiki, title, start, end))
        if "redirect" in page:
            return dict(result, redirect=True)
        if result.get("pageid", page["pageid"]) != page["pageid"]:
            return dict(result, gap=True)
        result.update(pageid=page["pageid"], canonical=page["title"])
        points = result["points"]
        for r in page.get("revisions", []):
            if (
                "size" not in r
                or "parentid" not in r
                or {"userhidden", "texthidden", "suppressed"}.intersection(r)
            ):
                result["gap"] = True
                continue
            if points and points[-1]["rid"] != r["parentid"]:
                result["gap"] = True
            points.append(
                {
                    "at": r["timestamp"],
                    "rid": r["revid"],
                    "parent": r["parentid"],
                    "size": r["size"],
                    "actor": normalize(r["user"]) if r.get("userid") and r.get("user") else "",
                    "actor_id": r.get("userid", 0),
                }
            )
        if len(points) >= 5000:
            result["gap"] = True
            break
    if result.get("pageid") and not result.get("gap") and (not points or points[0]["parent"]):
        first = wiki.get(
            pageids=result["pageid"],
            prop="revisions",
            rvdir="newer",
            rvlimit=1,
            rvprop="ids|timestamp",
        )["query"]["pages"][0].get("revisions", [])
        if not first or first[0].get("parentid") != 0 or "suppressed" in first[0]:
            return dict(result, gap=True)
        created = stamp(first[0]["timestamp"])
        if created < start:
            result["prior_rid"] = first[0]["revid"]
        elif created > end and not points:
            result["vacant"] = vacant(wiki, title, start, end)
        else:
            result["gap"] = True
    return result
