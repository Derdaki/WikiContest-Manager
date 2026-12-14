"""Pure replay. Inputs are normalized changes, never current totals or HTML."""

from collections import Counter, defaultdict
from datetime import timedelta
from heapq import heappop, heappush
from itertools import count

from .wiki import iso, stamp


def checked(config):
    allowed = {
        "global",
        "new",
        "development",
        "expires",
        "expires_new",
        "expires_development",
        "release",
        "sections",
        "repeat",
        "points_new",
        "points_development",
        "registration",
    }
    if not isinstance(config, dict) or set(config) - allowed:
        raise ValueError("Unknown rule")
    for name, val in config.items():
        if name == "sections":
            if (
                not isinstance(val, dict)
                or len(val) > 100
                or any(
                    not isinstance(k, str) or not k or type(v) != int or not 1 <= v <= 1000
                    for k, v in val.items()
                )
            ):
                raise ValueError("Invalid section cap")
        elif name in ("release", "registration"):
            if type(val) != bool:
                raise ValueError("Expected boolean")
        elif type(val) != int or not 0 <= val <= 10000:
            raise ValueError("Invalid rule value")
    if not any(config.get(x) for x in ("global", "new", "development", "sections")):
        raise ValueError("Choose a limit")
    return config


def delta(before, after):
    def index(rows):
        return {(r.get("user"), r.get("article")): r for r in rows if not r.get("issue")}

    left, right = index(before), index(after)
    return {
        "remove": [list(k) for k in sorted(left.keys() - right.keys())],
        "put": [r for k, r in right.items() if left.get(k) != r],
        "issues": [r for r in after if r.get("issue")],
    }


def replay(changes, policies, start, end, facts=None, aliases=None):
    """Group same-second transitions across sources. A stable final excess can open a case.
    An excess depending solely on within-second ordering is queued for review instead.
    """
    facts = facts or {}
    aliases = aliases or {}
    heap = []
    serial = count()

    def schedule(at, kind, data):
        if at <= end:
            heappush(heap, (max(start, at), next(serial), kind, data))

    for change in changes:
        schedule(change["at"], "revision", change)
    for version in policies:
        schedule(version["effective"], "policy", version)
    for title, f in facts.items():
        if f.get("through"):
            schedule(stamp(f["through"]) + timedelta(seconds=1), "stale", title)
        for point in f.get("points", []):
            schedule(stamp(point["at"]), "size", (title, point))
    rows = {}
    by_user = defaultdict(set)
    sizes = {}
    made = {}
    best = {}
    events = []
    episodes = []
    opened = {}
    issues = []
    current_issues = {}
    peak = Counter()
    last_count = Counter()
    previous_scopes = {}
    config = {}
    version = 0
    historical_issues = {}
    gaps = []
    registered = set()
    duplicates = set()

    def duration(r):
        return config.get("expires_" + r["kind"], config.get("expires", 0))

    def state(r, at):
        status = r["state"]
        title = r["article"]
        if status == "pending" and r.get("min_bytes"):
            f = facts.get(title, {})
            point = sizes.get(title)
            r.pop("reason", None)
            r.pop("prior_rid", None)
            if not f:
                r["reason"] = "unchecked"
                return "pending"
            for reason in ("invalid", "gap", "redirect", "prior_rid"):
                if f.get(reason):
                    if reason == "prior_rid":
                        r["prior_rid"] = f[reason]
                    r["reason"] = reason
                    return "pending"
            qualifying = best.get((title, r["user"]))
            creator = made.get(title)
            if creator and creator["actor"] == r["user"]:
                if r.get("actor_id") and (
                    r["actor_id"] != creator.get("actor_id")
                    or r.get("creation_rid") != creator["rid"]
                ):
                    r["reason"] = "creator_mismatch"
                    return "pending"
                if qualifying and qualifying["size"] >= r["min_bytes"]:
                    if creator.get("actor_id") != qualifying.get("actor_id"):
                        r["reason"] = "creator_mismatch"
                        return "pending"
                    r.setdefault("completion_rid", qualifying["rid"])
                    r.setdefault("completion_at", qualifying["at"])
                    r.setdefault("completion_size", qualifying["size"])
                    if stamp(r["completion_at"]) < r["created"]:
                        r["reason"] = "before_assignment"
                    return "completed"
            if f.get("through") and iso(at) > f["through"]:
                r["reason"] = "stale_evidence"
                return "pending"
            if f.get("vacant"):
                status = "active"
                r["reason"] = "awaiting_creation"
            elif f.get("missing") or f.get("vacant") is False:
                r["reason"] = "title_history"
                return "pending"
            elif not point and f.get("points") and f["points"][0]["parent"] == 0:
                status = "active"
            elif not creator:
                r["reason"] = "no_creation"
                return "pending"
            elif creator["actor"] != r["user"]:
                r["reason"] = "creator_mismatch"
                return "pending"
            elif point and point["size"] >= r["min_bytes"]:
                r["reason"] = "other_growth"
                return "pending"
            else:
                status = "active"
                r["reason"] = "below_threshold"
        if status == "active" and duration(r) and r["created"] + timedelta(hours=duration(r)) <= at:
            return "expired"
        return status

    def counted(s):
        return s == "active" or s == "expired" and not config.get("release", False)

    def group(user):
        out = {}
        for k in sorted(by_user[user]):
            r = rows[k]
            if not counted(r["current"]):
                continue
            ident = aliases.get(r["article"], r["article"])
            if ident in out:
                duplicates.add((user, ident))
            out.setdefault(ident, r)
        return list(out.values())

    def close(k, at, trigger):
        e = opened.pop(k)
        e.update(
            end=iso(at), closing=trigger, duration=int((at - stamp(e["start"])).total_seconds())
        )

    def log(r, at, action, rid):
        events.append(
            {
                "user": r["user"],
                "article": r["article"],
                "page": r["page"],
                "kind": r["kind"],
                "at": iso(at),
                "rid": rid,
                "action": action,
                "signed": r.get("signed", ""),
                "completion_rid": r.get("completion_rid"),
                "completion_size": r.get("completion_size"),
                "version": version,
            }
        )

    while heap:
        at = heap[0][0]
        batch = []
        while heap and heap[0][0] == at:
            batch.append(heappop(heap))
        affected = set()
        triggers = defaultdict(list)
        directions = defaultdict(set)
        first = len(events)
        recheck = False
        for _, _, kind, item in batch:
            if kind == "policy":
                config = checked(item["config"])
                version = item["version"]
                recheck = True
                for k, r in rows.items():
                    if duration(r):
                        exp = r["created"] + timedelta(hours=duration(r))
                        if exp > at:
                            schedule(exp, "expiry", k)
            elif kind == "size":
                title, point = item
                sizes[title] = point
                if point["parent"] == 0:
                    made[title] = point
                pair = (title, point["actor"])
                if pair not in best or best[pair]["size"] < point["size"]:
                    best[pair] = point
                for r in rows.values():
                    if r["article"] == title:
                        affected.add(r["user"])
                        triggers[r["user"]].append(point["rid"])
            elif kind == "stale":
                affected.update(r["user"] for r in rows.values() if r["article"] == item)
            elif kind == "expiry":
                if item in rows:
                    affected.add(item[1])
            else:
                ch = item
                page = ch["page"]
                rid = ch["rid"]
                d = ch["delta"]
                if ch.get("gap"):
                    gaps.append((page, rid, ch["gap"]))
                current_issues[page] = [
                    dict(r, page=page, rid=rid, at=iso(at)) for r in d.get("issues", [])
                ]
                for problem in d.get("issues", []):
                    historical_issues.setdefault(
                        (page, problem["issue"], problem.get("row")),
                        dict(problem, page=page, rid=rid, at=iso(at)),
                    )
                if ch["kind"] == "registration":
                    for u, _ in d["remove"]:
                        registered.discard(u)
                    for r in d["put"]:
                        if r["state"] == "registered":
                            registered.add(r["user"])
                        else:
                            registered.discard(r["user"])
                    continue
                for u, a in d["remove"]:
                    k = (page, u, a)
                    old = rows.pop(k, None)
                    if old:
                        by_user[u].discard(k)
                        affected.add(u)
                        triggers[u].append(rid)
                        if counted(old["current"]):
                            directions[u].add("-")
                        log(old, at, "released", rid)
                for rec in d["put"]:
                    u = rec["user"]
                    a = rec["article"]
                    k = (page, u, a)
                    old = rows.get(k)
                    affected.add(u)
                    triggers[u].append(rid)
                    created = (
                        old["created"] if old and old["current"] in ("active", "pending") else at
                    )
                    r = rows[k] = dict(
                        rec,
                        page=page,
                        rid=rid,
                        created=created,
                        kind=ch["kind"],
                        section=ch.get("section", ""),
                        min_bytes=ch.get("min_bytes", 0),
                    )
                    by_user[u].add(k)
                    r["current"] = state(r, at)
                    if counted(r["current"]):
                        directions[u].add("+")
                    elif old and counted(old["current"]):
                        directions[u].add("-")
                    if duration(r) and created + timedelta(hours=duration(r)) > at:
                        schedule(created + timedelta(hours=duration(r)), "expiry", k)
                    log(r, at, r["current"], rid)
        if recheck:
            affected.update(by_user)
        for u in sorted(affected):
            for k in sorted(by_user[u]):
                r = rows[k]
                new = state(r, at)
                if new != r["current"]:
                    directions[u].add("+" if counted(new) else "-")
                    r["current"] = new
                    log(r, at, new, (triggers[u] or [r["rid"]])[-1])
            active = group(u)
            n = len(active)
            peak[u] = max(peak[u], n)
            last_count[u] = n
            before = previous_scopes.get(u, {})
            aggregate = Counter()
            for rr in active:
                aggregate[rr["kind"]] += 1
                aggregate["section:" + rr["section"]] += 1
            aggregate["global"] = n
            previous_scopes[u] = aggregate
            limits = {scope: config.get(scope, 0) for scope in ("global", "new", "development")}
            limits.update({"section:" + k: v for k, v in config.get("sections", {}).items()})
            for who, scope in list(opened):
                if who == u and not limits.get(scope):
                    close((u, scope), at, triggers[u])
            for scope, cap in limits.items():
                if not cap:
                    continue
                relevant = [
                    r for r in active if scope in ("global", r["kind"], "section:" + r["section"])
                ]
                num = len(relevant)
                idx = (u, scope)
                if len(directions[u]) > 1 and len(set(triggers[u])) > 1 and num <= cap:
                    issues.append(
                        {
                            "user": u,
                            "at": iso(at),
                            "issue": "same-second ordering",
                            "rid": triggers[u][-1],
                            "evidence": triggers[u],
                        }
                    )
                if num <= cap:
                    if idx in opened:
                        close(idx, at, triggers[u])
                    continue
                if idx not in opened:
                    e = {
                        "user": u,
                        "scope": scope,
                        "before": before.get(scope, 0),
                        "items": [],
                        "version": version,
                        "limit": cap,
                        "start": iso(at),
                        "end": None,
                        "peak": num,
                        "excess": num - cap,
                        "articles": [],
                        "sources": [],
                        "revisions": [],
                        "versions": [],
                        "trigger": triggers[u],
                        "rid": (triggers[u] or [relevant[-1]["rid"]])[-1],
                    }
                    opened[idx] = e
                    episodes.append(e)
                e = opened[idx]
                e["peak"] = max(e["peak"], num)
                e["excess"] = max(e["excess"], num - cap)
                identifiers = {(z["page"], z["article"], z["rid"]) for z in e["items"]}
                for rr in relevant:
                    ident = (rr["page"], rr["article"], rr["rid"])
                    if ident not in identifiers:
                        e["items"].append(
                            {k: rr[k] for k in ("article", "kind", "page", "rid", "section")}
                            | {"created": iso(rr["created"])}
                        )
                for name, values in (
                    ("articles", [r["article"] for r in relevant]),
                    ("sources", [r["page"] for r in relevant]),
                    ("revisions", [r["rid"] for r in relevant]),
                    ("versions", [version]),
                ):
                    e[name] = sorted(set(e[name] + values))
        for event in events[first:]:
            event["count"] = last_count[event["user"]]
    history = defaultdict(list)
    for ev in events:
        history[ev["user"]].append(ev)
    for e in episodes:
        stop = e["end"] or iso(end)
        e["observed_seconds"] = int((stamp(stop) - stamp(e["start"])).total_seconds())
        titles = set(e["articles"])
        e["timeline"] = [
            ev
            for ev in history[e["user"]]
            if e["start"] <= ev["at"] <= stop and ev["article"] in titles
        ]
        for item in e["items"]:
            for change in history[e["user"]]:
                if (
                    change["article"] != item["article"]
                    or change["page"] != item["page"]
                    or change["at"] < item["created"]
                ):
                    continue
                if change["action"] in ("completed", "released", "cancelled"):
                    item.update(
                        outcome=change["action"],
                        outcome_at=change["at"],
                        outcome_rid=change.get("completion_rid") or change["rid"],
                    )
                    break
    reservations = []
    people = {}
    for u in sorted(set(by_user) | registered):
        active = group(u)
        counts = Counter()
        for k in sorted(by_user[u]):
            r = rows[k]
            s = r["current"]
            counts[s] += 1
            reservations.append(dict(r, created=iso(r["created"]), state=s))
        for kind in ("new", "development"):
            counts[kind] = sum(r["kind"] == kind for r in active)
        people[u] = {
            "active": len(active),
            "peak": peak[u],
            "registered": u in registered,
            "counts": dict(counts),
            "episodes": sum(e["user"] == u for e in episodes),
        }
        if config.get("registration") and u not in registered:
            issues.append({"user": u, "at": iso(end), "issue": "registration not verified"})
    for cur in current_issues.values():
        issues.extend(cur)
    return {
        "people": people,
        "reservations": reservations,
        "events": events,
        "episodes": episodes,
        "issues": issues,
        "gaps": gaps,
        "duplicates": len(duplicates),
        "history_flags": len(historical_issues),
        "history_evidence": list(historical_issues.values()),
    }
