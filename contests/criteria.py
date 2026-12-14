"""Validated, data-only completion plans. Policy versions own immutable copies."""

from .parsing import key, normalize
from .wiki import iso

METRICS = (
    "total_bytes",
    "added_bytes",
    "net_bytes",
    "percent_growth",
    "words",
    "added_words",
    "references",
    "marker",
    "manual",
)
TEXT = {"words", "added_words", "references"}
HISTORY = set(METRICS) - {"manual", "marker"}
KINDS = ("new", "development", "custom")
SCOPE = ("contest", "type", "section", "article")
SCORE_KEYS = (
    "fixed_new",
    "fixed_development",
    "fixed_custom",
    "range_start",
    "range_end",
    "step_bytes",
    "step_points",
    "max_points",
    "quality_max",
)


def integer(n, lo=0, hi=10000000):
    return type(n) is int and lo <= n <= hi


def label(x, n=100):
    return (
        isinstance(x, str)
        and 0 < len(x) <= n
        and x.strip() == x
        and not any(ord(c) < 32 and not (n == 500 and c in "\r\n") for c in x)
    )


def validate(name, value):
    if name == "scoring":
        if (
            not isinstance(value, dict)
            or set(value) - set(SCORE_KEYS)
            or not all(integer(x) for x in value.values())
        ):
            raise ValueError("Invalid scoring")
        if bool(value.get("step_bytes")) != bool(value.get("step_points")) or (
            value.get("range_end") and value["range_end"] < value.get("range_start", 0)
        ):
            raise ValueError("Invalid range")
        return
    if not isinstance(value, list) or len(value) > 100:
        raise ValueError("Invalid rules")
    seen = set()
    for row in value:
        if not isinstance(row, dict) or not row:
            raise ValueError("Invalid entry")
        if name == "pools":
            if (
                set(row) != {"name", "sections", "limit"}
                or not label(row["name"])
                or not integer(row["limit"], 1, 1000)
                or not isinstance(row["sections"], list)
                or not 2 <= len(row["sections"]) <= 100
                or not all(label(s) for s in row["sections"])
                or len(set(row["sections"])) != len(row["sections"])
            ):
                raise ValueError("Invalid section pool")
            ident = row["name"]
        else:
            if set(row) != {
                "scope",
                "target",
                "logic",
                "conditions",
                "hours",
                "expire_release",
                "auto",
                "evidence",
            }:
                raise ValueError("Invalid fields")
            scope, target = row["scope"], row["target"]
            if (
                scope not in SCOPE
                or (
                    target != ""
                    if scope == "contest"
                    else not label(target, 255 if scope == "article" else 100)
                )
                or (scope == "type" and target not in KINDS)
            ):
                raise ValueError("Invalid scope")
            if (
                row["logic"] not in ("all", "any")
                or not integer(row["hours"], 0, 10000)
                or type(row["auto"]) is not bool
                or type(row["expire_release"]) is not bool
                or not label(row["evidence"], 500)
            ):
                raise ValueError("Invalid controls")
            terms = row["conditions"]
            if not isinstance(terms, list) or not 1 <= len(terms) <= 6:
                raise ValueError("Conditions required")
            for term in terms:
                if (
                    not isinstance(term, dict)
                    or set(term) != {"metric", "threshold"}
                    or term["metric"] not in METRICS
                    or not integer(term["threshold"], 1)
                    or (term["metric"] in ("manual", "marker") and term["threshold"] != 1)
                ):
                    raise ValueError("Bad threshold")
            if len({t["metric"] for t in terms}) != len(terms):
                raise ValueError("Duplicate condition")
            ident = (scope, normalize(target) if scope == "article" else target)
        if ident in seen:
            raise ValueError("Duplicate scope")
        seen.add(ident)


def select_rule(config, r):
    levels = {
        "contest": "",
        "type": r["kind"],
        "section": r.get("section", ""),
        "article": normalize(r["article"]),
    }
    matches = (
        rule
        for rule in config.get("plans", ())
        if levels[rule["scope"]]
        == (normalize(rule["target"]) if rule["scope"] == "article" else rule["target"])
    )
    return max(matches, key=lambda rule: SCOPE.index(rule["scope"]), default=None)


def draft(c):
    if c.simulation_only:
        return {}
    return getattr(getattr(c, "analysis", None), "preferences", {}).get("blueprint", {})


def needs(changes, configs, cutoff):
    requirements = {}
    for ch in changes:
        if ch["kind"] not in KINDS or ch["at"] > cutoff:
            continue
        for row in ch["delta"]["put"]:
            for cfg in configs:
                rule = select_rule(cfg, dict(row, kind=ch["kind"], section=ch.get("section", "")))
                if not rule:
                    continue
                metrics = {t["metric"] for t in rule["conditions"]}
                need = requirements.setdefault(row["article"], {"start": ch["at"], "text": False})
                need["start"] = min(need["start"], ch["at"])
                need["text"] |= bool(metrics & TEXT)
    return requirements


def permit_key(row, rule, version):
    return key(
        "task-proof",
        row["page"],
        row.get("reservation_rid", row["rid"]),
        row["article"],
        row["user"],
        iso(row["created"]),
        version,
        rule,
    )


def measure(rule, values):
    """Three-valued AND/OR with exact integer comparison for growth percentages."""
    parts = []
    for term in rule["conditions"]:
        m = term["metric"]
        v = values.get(m)
        target = term["threshold"]
        parts.append(
            {
                **term,
                "observed": v,
                "remaining": max(0, target - v) if v is not None else None,
                "percent": min(100, max(0, int(100 * v / target))) if v is not None else 0,
                "met": v >= target if v is not None else None,
            }
        )
    states = [x["met"] for x in parts]
    if rule["logic"] == "all":
        known = False if False in states else None if None in states else True
    else:
        known = True if True in states else None if None in states else False
    return known, parts


class Progress:
    """Cumulative per-booking deltas. Size observations are consumed in chronological order."""

    def __init__(self, r, rule, version, f):
        self.created = r["created"]
        self.rule = rule
        self.version = version
        self.signature = permit_key(r, rule, version)
        self.derived = set()
        self.f = f or {}
        self.points = self.f.get("points", [])
        self.index = 0
        self.base = self.f.get("baseline")
        when = iso(r["created"])
        while self.index < len(self.points) and self.points[self.index]["at"] < when:
            self.base = self.points[self.index]
            self.index += 1
        self.previous = self.base
        self.actor_id = r.get("actor_id")
        self.net = self.other = self.bots = self.unknown = 0
        self.bad = None
        self.ambiguous = False
        self.qualified = None
        self.latest = None
        self.edits = []
        self.new = r["kind"] == "new"
        self.needs = any(t["metric"] in HISTORY for t in rule["conditions"])
        if (
            r.get("uncertain_start")
            or self.f.get("gap")
            or self.f.get("invalid")
            or self.f.get("redirect")
            or self.f.get("prior_rid")
            or self.f.get("uncertain")
        ):
            self.bad = "history_gap"
        elif not self.f or not self.f.get("through") or self.f.get("building"):
            self.bad = "unchecked"
        elif self.f.get("from", "") > when:
            self.bad = "no_baseline"
        elif self.base and self.new:
            self.bad = "prior_rid"
        elif not self.base and not self.new or self.base and self.base["at"] >= when:
            self.bad = "no_baseline"
        elif self.base and (
            self.base.get("hidden") or self.base.get("redirect") or self.base.get("size") is None
        ):
            self.bad = "history_gap"
        self.hashes = {self.base["sha1"]} if self.base and self.base.get("sha1") else set()

    def consume(self, p, r):
        if self.bad:
            return
        old = self.previous
        if (
            p.get("parent") != (old["rid"] if old else 0)
            or p.get("hidden")
            or p.get("redirect")
            or p.get("size") is None
            or (old and p["at"] < old["at"])
        ):
            self.bad = "history_gap"
            return
        if p["at"] == iso(r["created"]):
            self.bad = "ambiguous_time"
            return
        delta = p["size"] - (old["size"] if old else 0)
        self.previous = self.latest = p
        if p.get("revert") or (
            p.get("sha1") in self.hashes and p.get("sha1") != (old or {}).get("sha1")
        ):
            self.ambiguous = True
        if p.get("sha1"):
            self.hashes.add(p["sha1"])
        own = p.get("actor") == r["user"]
        if not old and self.new and (not own or not p.get("actor_id") or p.get("bot") is not False):
            self.bad = "creator_mismatch"
            return
        if p.get("bot") is True:
            self.bots += delta
            role = "bot_bytes"
        elif (
            p.get("bot") is not False
            or (own and (not p.get("actor_id") or self.actor_id and self.actor_id != p["actor_id"]))
            or (not own and self.actor_id and self.actor_id == p.get("actor_id"))
        ):
            self.unknown += delta
            role = "unattributed_bytes"
            self.ambiguous = True
        elif own:
            self.actor_id = p["actor_id"]
            self.net += delta
            role = "net_bytes"
        else:
            self.other += delta
            role = "other_bytes"
        self.edits.append({"rid": p["rid"], "at": p["at"], "change": delta, "role": role})
        if delta < 0 and not own and self.net > 0:
            self.ambiguous = True

    def update(self, r, at, manual):
        through = self.f.get("through")
        when = iso(at)
        rule = self.rule
        while self.index < len(self.points) and self.points[self.index]["at"] <= when:
            p = self.points[self.index]
            self.index += 1
            if through and p["at"] > through:
                break
            self.consume(p, r)
        proof = manual.get(self.signature, {})
        values = {
            "manual": int(bool(proof.get("manual"))),
            "marker": int(r["state"] == "completed"),
        }
        old = self.base or {}
        curr = self.previous or {}
        size = curr.get("size", 0)
        initial = old.get("size", 0)
        bad = self.bad
        if through and when > through:
            bad = "stale_evidence"
        if not bad and not self.previous and not self.f.get("vacant") and not self.points:
            bad = "title_history"
        if not bad:
            values.update(total_bytes=size, added_bytes=size - initial)
            if initial:
                values["percent_growth"] = (size - initial) * 100 // initial
            if not self.ambiguous:
                values["net_bytes"] = self.net
            if curr.get("words") is not None:
                values["words"] = curr["words"]
                if old.get("words") is not None or self.new:
                    values["added_words"] = curr["words"] - old.get("words", 0)
            if curr.get("refs") is not None and (old.get("refs") is not None or self.new):
                values["references"] = len(set(curr["refs"]) - set(old.get("refs", [])))
        satisfied, parts = measure(rule, values)
        r.update(
            rule=rule,
            rule_version=self.version,
            proof_key=self.signature,
            checks=parts,
            original_size=initial if old or self.new else None,
            baseline_rid=old.get("rid"),
            baseline_at=old.get("at"),
            observed_size=curr.get("size"),
            size_rid=curr.get("rid"),
            participant_net=self.net,
            other_bytes=self.other,
            bot_bytes=self.bots,
            unattributed_bytes=self.unknown,
            uncertain_attribution=self.ambiguous,
            measured_through=through,
            recent_edits=self.edits[-12:],
            edit_count=len(self.edits),
            manual_confirmed=bool(proof.get("manual")),
            manual_released=bool(proof.get("unlock")),
        )
        if (
            self.new
            and not bad
            and not self.previous
            and (self.f.get("vacant") or self.points)
            and satisfied is None
            and rule["logic"] == "all"
        ):
            satisfied = False
        r.pop("reason", None)
        if self.qualified is None and satisfied:
            self.qualified = {
                "completion_at": when,
                "completion_rid": (self.latest or {}).get("rid")
                if self.latest and self.latest["at"] == when
                else None,
                "completion_size": curr.get("size"),
                "eligible_bytes": self.net
                if not self.ambiguous and self.latest and not bad
                else None,
                "qualification_checks": parts,
            }
            if values["marker"] and not self.qualified["completion_rid"]:
                self.qualified["completion_rid"] = r["rid"]
        if self.qualified:
            r.update(self.qualified)
            r["review_required"] = bool(
                self.needs and (bad or self.ambiguous or satisfied is not True)
            )
            if not rule["auto"] and not proof.get("unlock"):
                return "held"
            return "completed"
        if satisfied is None:
            r["reason"] = bad or ("attribution_review" if self.ambiguous else "unmeasured")
            return "pending"
        return "active"


def score(config, r, quality=None):
    plan = config.get("scoring")
    if r.get("review_required") or r.get("uncertain_attribution") and r.get("proof_key"):
        return None
    if not plan:
        return config.get("points_" + r["kind"], 0)
    value = plan.get("fixed_" + r["kind"], 0)
    if plan.get("step_bytes"):
        eligible = r.get("eligible_bytes") if r.get("proof_key") else r.get("participant_net")
        if eligible is None:
            return None
        if plan.get("range_end"):
            eligible = min(eligible, plan["range_end"])
        value += (
            max(0, eligible - plan.get("range_start", 0))
            // plan["step_bytes"]
            * plan["step_points"]
        )
    if plan.get("quality_max"):
        if not integer(quality, 0, plan["quality_max"]):
            return None
        value += quality
    return min(plan.get("max_points") or value, value)
