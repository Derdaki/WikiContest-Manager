"""Pure replay. Inputs are normalized changes, never current totals or HTML."""

from collections import Counter, defaultdict
from datetime import timedelta
from heapq import heappop, heappush
from itertools import count

from . import criteria as rules
from .completion import Ledger, available, resolve
from .wiki import iso, stamp


def checked(config):
    allowed = {
        "plans",
        "pools",
        "scoring",
        "custom",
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
        if name in ("plans", "pools", "scoring"):
            rules.validate(name, val)
        elif name == "sections":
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
    if not any(
        config.get(x)
        for x in ("global", "new", "development", "custom", "sections", "pools", "plans")
    ):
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


def replay(
    changes, policies, start, end, facts=None, aliases=None, confirmations=(), private=False
):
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

    progress = {}
    manual = defaultdict(dict)
    for approval in confirmations:
        schedule(approval["at"], "confirmation", approval)
    criteria = defaultdict(set)
    for change in changes:
        schedule(change["at"], "revision", change)
        if change["kind"] == "new" and change.get("min_bytes"):
            for row in change["delta"]["put"]:
                criteria[row["article"]].add((change["min_bytes"], change.get("basis", "total")))
    versions = {}
    for version in policies:
        versions[version["version"]] = version["config"]
        schedule(version["effective"], "policy", version)
    for title, f in facts.items():
        if f.get("through"):
            schedule(stamp(f["through"]) + timedelta(seconds=1), "stale", title)
        for point in sorted(f.get("points", []), key=lambda p: (p["at"], p["rid"])):
            if not f.get("through") or point["at"] <= f["through"]:
                schedule(stamp(point["at"]), "size", (title, point))
    rows = {}
    by_user = defaultdict(set)
    by_title = defaultdict(set)
    ledgers = {title: Ledger(options) for title, options in criteria.items()}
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

    def rule_for(r):
        if not config.get("plans"):
            return None
        return rules.select_rule(config, r)

    def duration(r):
        rule = rule_for(r)
        if rule:
            return rule["hours"]
        return config.get("expires_" + r["kind"], config.get("expires", 0))

    def state(r, at):
        status = r["state"]
        title = r["article"]
        plan = rule_for(r)
        ident = (r["page"], r["user"], title)
        prior = progress.get(ident)
        if r.get("expired_release_at"):
            return "released"
        if (
            prior
            and prior.qualified
            and prior.created == r["created"]
            and r.get("current") == "completed"
        ):
            # Once a slot has been released, a later policy cannot re-open it.
            plan = prior.rule
        if not plan and prior:
            # Falling back to a source rule must also clear the previous proof and controls.
            progress.pop(ident, None)
            for field in prior.derived:
                r.pop(field, None)
        if plan and status in ("released", "cancelled", "expired", "invalid", "ambiguous"):
            r.update(rule=plan, rule_version=version)
            return status
        if plan:
            tracker = prior
            if (
                not tracker
                or (
                    tracker.version != version
                    and not (tracker.qualified and r.get("current") == "completed")
                )
                or tracker.rule != plan
                or tracker.created != r["created"]
            ):
                tracker = rules.Progress(r, plan, version, facts.get(title))
                if prior:
                    tracker.derived.update(prior.derived)
                progress[ident] = tracker
                for field in (
                    "completion_at",
                    "completion_rid",
                    "completion_size",
                    "qualification_checks",
                    "eligible_bytes",
                    "review_required",
                ):
                    r.pop(field, None)
            baseline_keys = set(r)
            status = tracker.update(r, at, manual)
            tracker.derived.update(r.keys() - baseline_keys)
        elif (
            r["kind"] == "new"
            and r["min_bytes"]
            and (
                status in ("pending", "completed") or status == "active" and r.get("verify_active")
            )
        ):
            status = resolve(r, at, facts.get(title), ledgers[title])
        if status == "active" and duration(r) and r["created"] + timedelta(hours=duration(r)) <= at:
            if plan:
                if plan["expire_release"]:
                    r["expired_release_at"] = iso(at)
                    return "released"
                return "expired"
            return "expired"
        return status

    def counted(s, row=None):
        return (
            s in ("active", "held")
            or s == "expired"
            and (bool(row and row.get("rule")) or not config.get("release", False))
        )

    def matches(scope, r):
        if not scope or scope == "global":
            return True
        if scope.startswith("pool:"):
            return any(
                scope == "pool:" + g["name"] and r.get("section") in g["sections"]
                for g in config.get("pools", [])
            )
        return scope in (r.get("kind"), "section:" + r.get("section", ""))

    def group(user, uncertain=False, scope=None):
        out = {}
        for k in sorted(by_user[user]):
            r = rows[k]
            if not matches(scope, r):
                continue
            if not (
                r["current"] in ("pending", "ambiguous", "invalid")
                if uncertain
                else counted(r["current"], r)
            ):
                continue
            ident = aliases.get(r["article"], r["article"])
            if ident in out:
                duplicates.add((user, ident))
            out.setdefault(ident, r)
        if uncertain:
            for problems in current_issues.values():
                for problem in problems:
                    if (
                        problem.get("user") != user
                        or not problem.get("article")
                        or problem.get("issue") != "unknown status"
                    ):
                        continue
                    if not matches(scope, problem):
                        continue
                    out.setdefault(aliases.get(problem["article"], problem["article"]), problem)
            for row in group(user, scope=scope):
                out.pop(aliases.get(row["article"], row["article"]), None)
        return list(out.values())

    def close(k, at, trigger, uncertain=False):
        e = opened.pop(k)
        if uncertain:
            e["uncertain_end"] = True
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
                "eligible_bytes": r.get("eligible_bytes"),
                "participant_net": r.get("participant_net"),
                "reason": r.get("reason"),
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
            elif kind == "confirmation":
                manual[item["key"]][item["action"]] = iso(at)
                affected.add(item["user"])
            elif kind == "size":
                title, point = item
                if title in ledgers:
                    ledgers[title].advance(point)
                if title not in ledgers and not config.get("plans"):
                    continue
                for ref in sorted(by_title[title]):
                    r = rows[ref]
                    if r["kind"] == "new" or rule_for(r) or ref in progress:
                        affected.add(r["user"])
                        triggers[r["user"]].append(point["rid"])
            elif kind == "stale":
                affected.update(ref[1] for ref in by_title[item])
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
                    dict(
                        r,
                        page=page,
                        rid=rid,
                        at=iso(at),
                        kind=ch["kind"],
                        section=ch.get("section", ""),
                    )
                    for r in d.get("issues", [])
                ]
                for problem in current_issues[page]:
                    if problem.get("issue") == "unknown status" and problem.get("user"):
                        affected.add(problem["user"])
                        by_user.setdefault(problem["user"], set())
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
                    progress.pop(k, None)
                    if old:
                        by_user[u].discard(k)
                        by_title[a].discard(k)
                        affected.add(u)
                        triggers[u].append(rid)
                        if counted(old["current"], old):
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
                        old["created"]
                        if old
                        and old["current"] in ("active", "pending", "completed", "expired", "held")
                        else at
                    )
                    r = rows[k] = dict(
                        rec,
                        page=page,
                        rid=rid,
                        created=created,
                        kind=ch["kind"],
                        section=ch.get("section", ""),
                        min_bytes=ch.get("min_bytes", 0) if ch["kind"] == "new" else 0,
                        basis=ch.get("basis", "total"),
                        verify_active="basis" in ch,
                    )
                    if rule_for(r):
                        r["reservation_rid"] = (
                            old.get("reservation_rid", old["rid"])
                            if old and created == old["created"]
                            else rid
                        )
                    if rule_for(r) and (
                        ch.get("gap") or ch["at"] < start or old and old.get("uncertain_start")
                    ):
                        r["uncertain_start"] = True
                    by_user[u].add(k)
                    by_title[a].add(k)
                    r["current"] = state(r, at)
                    if counted(r["current"], r):
                        directions[u].add("+")
                    elif old and counted(old["current"], old):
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
                    directions[u].add("+" if counted(new, r) else "-")
                    r["current"] = new
                    log(
                        r,
                        at,
                        new,
                        r.get("completion_rid")
                        if new == "completed" and r.get("completion_rid")
                        else (triggers[u] or [r["rid"]])[-1],
                    )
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
            for task in ("new", "development", "custom"):
                aggregate[task] = len(group(u, scope=task))
            for pool in config.get("pools", []):
                name = "pool:" + pool["name"]
                aggregate[name] = len(group(u, scope=name))
            previous_scopes[u] = aggregate
            if private:
                continue
            limits = {
                scope: config.get(scope, 0) for scope in ("global", "new", "development", "custom")
            }
            limits.update({"section:" + k: v for k, v in config.get("sections", {}).items()})
            limits.update({"pool:" + g["name"]: g["limit"] for g in config.get("pools", [])})
            for who, scope in list(opened):
                if who == u and not limits.get(scope):
                    close((u, scope), at, triggers[u])
            for scope, cap in limits.items():
                if not cap:
                    continue
                relevant = active if scope == "global" else group(u, scope=scope)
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
                        unknown = group(u, True, None if scope == "global" else scope)
                        involved = set(opened[idx]["articles"])
                        close(
                            idx,
                            at,
                            triggers[u],
                            num + sum(r["article"] in involved for r in unknown) > cap,
                        )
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
                            | {
                                "created": iso(rr["created"]),
                                "rule": rr.get("rule"),
                                "checks": rr.get("checks"),
                                "original_size": rr.get("original_size"),
                                "observed_size": rr.get("observed_size"),
                                "baseline_rid": rr.get("baseline_rid"),
                            }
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
    uncertain = {}
    periods = defaultdict(list)
    for ev in events:
        history[ev["user"]].append(ev)
        k = (ev["page"], ev["user"], ev["article"])
        if ev["action"] in ("pending", "ambiguous", "invalid"):
            if k not in uncertain:
                uncertain[k] = ev
                ev["uncertain_until"] = None
                periods[k].append(ev)
        elif k in uncertain:
            uncertain.pop(k)["uncertain_until"] = ev["at"]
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
                        completion_size=change.get("completion_size"),
                        eligible_bytes=change.get("eligible_bytes"),
                        participant_net=change.get("participant_net"),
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
            if periods.get(k) and r.get("rule"):
                r["uncertain_periods"] = [
                    {"start": p["at"], "end": p["uncertain_until"], "reason": p["reason"]}
                    for p in periods[k]
                    if p["at"] >= iso(r["created"])
                ]
            chosen = versions.get(r.get("rule_version", version), config)
            if s in ("completed", "held") and chosen.get("scoring"):
                quality = chosen["scoring"].get("quality_max", 0)
                low = rules.score(chosen, r, 0)
                if low is not None:
                    r["score_range"] = [low, rules.score(chosen, r, quality)]
                    r["quality_max"] = quality
            reservations.append(dict(r, created=iso(r["created"]), state=s))
        for kind in ("new", "development", "custom"):
            counts[kind] = len(group(u, scope=kind))
            counts["uncertain_" + kind] = len(group(u, True, kind))
            counts["completed_" + kind] = len(
                {
                    aliases.get(rows[k]["article"], rows[k]["article"])
                    for k in by_user[u]
                    if rows[k]["kind"] == kind and rows[k]["current"] == "completed"
                }
            )
        counts["unfinished"] = len(active)
        counts["uncertain"] = len(group(u, True))
        counts["completed"] = len(
            {
                (rows[k]["kind"], aliases.get(rows[k]["article"], rows[k]["article"]))
                for k in by_user[u]
                if rows[k]["current"] == "completed"
            }
        )
        counts["slots"] = available(counts, config)
        caps = {"section:" + s: v for s, v in config.get("sections", {}).items()}
        caps.update({"pool:" + pool["name"]: pool["limit"] for pool in config.get("pools", [])})
        for scope, cap in caps.items():
            used = len(group(u, scope=scope))
            unknown = len(group(u, True, scope))
            counts["slots"].append(
                {
                    "scope": scope,
                    "limit": cap,
                    "used": used,
                    "uncertain": unknown,
                    "minimum": max(0, cap - used - unknown),
                    "maximum": max(0, cap - used),
                }
            )
        people[u] = {
            "active": len(active),
            "peak": peak[u],
            "registered": u in registered,
            "counts": dict(counts),
            "episodes": sum(e["user"] == u for e in episodes),
        }
        if not private and config.get("registration") and u not in registered:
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
