"""Resolve a stray slot marker only when independent public IDs agree."""

from collections import Counter

from .wiki import Unavailable, stamp


def proof(wiki, pageid, rid, row, until):
    raw, name = row["raw_user"], row["candidate"]
    users = wiki.get(list="users", ususers=raw + "|" + name)["query"]["users"]
    accounts = {u["name"]: u for u in users}
    actor = accounts.get(name, {}).get("userid")
    if not actor or not accounts.get(raw, {}).get("missing"):
        return None
    source = wiki.get(revids=rid, prop="revisions", rvprop="ids|userid|timestamp")["query"][
        "pages"
    ][0]
    edit = source["revisions"][0]
    if (
        source["pageid"] != pageid
        or edit["revid"] != rid
        or edit.get("userid") != actor
        or "userhidden" in edit
    ):
        return None
    page = wiki.get(
        titles=row["article"],
        prop="revisions|info",
        rvdir="newer",
        rvlimit=1,
        rvprop="ids|timestamp|userid",
    )["query"]["pages"][0]
    if page.get("ns") != 0 or "redirect" in page:
        return None
    creation = page["revisions"][0]
    if (
        creation.get("parentid") != 0
        or creation.get("userid") != actor
        or {"userhidden", "texthidden", "suppressed"}.intersection(creation)
        or not stamp(edit["timestamp"]) <= stamp(creation["timestamp"]) <= until
    ):
        return None
    return {
        "user": name,
        "article": row["article"],
        "state": "pending",
        "signed": "",
        "confidence": 1,
        "identity_rid": rid,
        "creation_rid": creation["revid"],
        "actor_id": actor,
        "raw_user": raw,
    }


def resolve_candidates(wiki, pageid, rid, current, previous, until):
    # Keep the introducing edit as the evidence throughout an uninterrupted run.
    prior = {(r["article"], r["raw_user"]): r for r in previous if r.get("raw_user")}
    counts = Counter(r.get("article") for r in current)
    budget = 4
    for i, row in enumerate(current):
        if not row.get("candidate") or counts[row["article"]] != 1:
            continue
        old = prior.get((row["article"], row["raw_user"]))
        if old:
            if old.get("identity_rid"):
                current[i] = old
            continue
        if budget <= 0:
            break
        budget -= 1
        try:
            replacement = proof(wiki, pageid, rid, row, until)
        except (KeyError, IndexError, ValueError, Unavailable):
            continue
        if replacement:
            current[i] = replacement
