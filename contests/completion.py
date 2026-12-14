"""Point-in-time evidence for the new-article slot rule, independent of scoring."""

from .wiki import iso, stamp

GREAT_THRESHOLD = 4000
GREAT_BASIS = "nonbot"


def criterion(c, source):
    if source.kind != "new":
        return 0, "total"
    if c.simulation_only:
        return GREAT_THRESHOLD, GREAT_BASIS
    defaults = getattr(getattr(c, "analysis", None), "preferences", {}) if c.pk else {}
    return source.parser.get("min_bytes", defaults.get("min_bytes", 0)), source.parser.get(
        "basis", defaults.get("basis", "total")
    )


class Ledger:
    """Advance once per observed revision. Never read a later size to close an earlier slot."""

    def __init__(self, criteria):
        self.criteria = criteria
        self.creator = None
        self.point = None
        self.first = {}
        self.excluded = 0
        self.unclear = 0
        self.certain_bot = 0
        self.net = 0
        self.gap = False
        self.bad_identity = False
        self.same_actor = False

    def advance(self, p):
        if (
            p.get("parent") != (self.point["rid"] if self.point else 0)
            or type(p.get("size")) is not int
            or p["size"] < 0
        ):
            self.gap = True
            return
        if self.gap:
            return
        diff = p["size"] - (self.point["size"] if self.point else 0)
        self.point = p
        if not p["parent"]:
            self.creator = p
        creator = self.creator
        self.same_actor = bool(creator.get("actor")) and p.get("actor") == creator.get("actor")
        if self.same_actor:
            if creator.get("actor_id") != p.get("actor_id"):
                self.bad_identity = True
            else:
                self.net += diff
        # Length deltas cannot tell which text a removal affected. Bound possible
        # remaining bot bytes rather than attributing every removal to the bot.
        if diff > 0:
            if p.get("bot") is True:
                self.excluded += diff
                self.certain_bot += diff
            elif p.get("bot") is not False:
                self.unclear += diff
        elif diff < 0:
            self.certain_bot = max(0, self.certain_bot + diff)
        self.excluded = min(self.excluded, p["size"])
        self.unclear = min(self.unclear, p["size"] - self.excluded)
        if not self.same_actor or self.bad_identity:
            return
        for threshold, basis in self.criteria:
            if (threshold, basis) in self.first or not threshold:
                continue
            eligible = self.eligible(basis)
            if eligible < threshold:
                continue
            if basis == "nonbot" and (
                not creator.get("actor_id")
                or creator.get("bot") is not False
                or p.get("bot") is not False
            ):
                continue
            self.first[threshold, basis] = {
                "completion_rid": p["rid"],
                "completion_at": p["at"],
                "completion_size": p["size"],
                "eligible_bytes": eligible,
                "participant_net": self.net,
            }

    def eligible(self, basis):
        size = self.point["size"]
        if basis == "nonbot":
            return size - self.excluded - self.unclear
        if basis == "participant":
            return min(size, max(0, self.net))
        return size


def resolve(r, at, f, ledger):
    """Return evidence-based state and retain the reason for every unresolved row."""

    def verdict(reason, status="pending"):
        r["reason"] = reason
        return status

    r.pop("reason", None)
    if not f:
        return verdict("unchecked")
    for reason in ("invalid", "gap", "redirect", "prior_rid"):
        if f.get(reason):
            if reason == "prior_rid":
                r["prior_rid"] = f[reason]
            return verdict(reason)
    threshold = r["min_bytes"]
    basis = r["basis"]
    point = ledger.point
    creator = ledger.creator
    if creator and (
        creator.get("actor") != r["user"]
        or r.get("actor_id")
        and (r["actor_id"] != creator.get("actor_id") or r.get("creation_rid") != creator["rid"])
    ):
        return verdict("creator_mismatch")
    evidence = ledger.first.get((threshold, basis))
    if evidence:
        r.pop("size_rid", None)
        r.pop("observed_size", None)
        r.update(evidence)
        if stamp(evidence["completion_at"]) < r["created"]:
            return verdict("before_assignment")
        return "completed"
    if f.get("through") and iso(at) > f["through"]:
        return verdict("stale_evidence")
    if ledger.gap:
        return verdict("gap")
    if not point:
        if f.get("vacant") or f.get("points") and f["points"][0].get("parent") == 0:
            return verdict("awaiting_creation", "active")
        return verdict(
            "title_history" if f.get("missing") or f.get("vacant") is False else "no_creation"
        )
    if (
        ledger.bad_identity
        or basis == "nonbot"
        and (not creator.get("actor_id") or creator.get("bot") is True)
    ):
        return verdict("creator_mismatch")
    r.update(
        observed_size=point["size"],
        size_rid=point["rid"],
        eligible_bytes=ledger.eligible(basis),
        participant_net=ledger.net,
    )
    if point["size"] < threshold:
        return verdict("below_threshold", "active")
    if basis == "nonbot":
        if (
            ledger.eligible(basis) < threshold <= point["size"] - ledger.certain_bot
            or creator.get("bot") is not False
        ):
            return verdict("bot_unverified")
        if ledger.eligible(basis) < threshold:
            return verdict("bot_growth", "active")
    if basis == "participant" and ledger.eligible(basis) < threshold:
        return verdict("net_below", "active")
    return verdict("other_growth")


def available(counts, config):
    """Bound slots without converting unresolved assignments into available capacity."""
    slots = []
    for scope in ("global", "new", "development", "custom"):
        cap = config.get(scope, 0)
        if not cap:
            continue
        used = counts.get("unfinished" if scope == "global" else scope, 0)
        unknown = counts.get("uncertain" if scope == "global" else "uncertain_" + scope, 0)
        remaining = max(0, cap - used)
        slots.append(
            {
                "scope": scope,
                "limit": cap,
                "used": used,
                "uncertain": unknown,
                "minimum": max(0, remaining - unknown),
                "maximum": remaining,
            }
        )
    return slots
