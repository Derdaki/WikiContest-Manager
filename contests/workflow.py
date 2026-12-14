from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.timezone import now

from .access import independent
from .criteria import draft, score, select_rule
from .models import Audit, Contest, Decision
from .parsing import key


def decision_fingerprint(data):
    return key(
        {
            k: v
            for k, v in data.items()
            if k not in ("duration", "observed_seconds", "measured_through")
        }
    )


REVIEW = [
    "pending",
    "information",
    "confirmed",
    "dismissed",
    "warning",
    "resolved",
    "escalated",
    "appealed",
]


def audit(c, user, action, **details):
    Audit.objects.create(contest=c, actor=user, action=action, details=details)


@transaction.atomic
def decide(c, user, digest, action, reason, quality=None):
    c = Contest.objects.select_for_update().get(pk=c.pk)
    if not c.memberships.filter(user=user, role__in=["owner", "organizer", "reviewer"]).exists():
        raise PermissionDenied
    r = (
        c.records.select_for_update()
        .filter(key=digest, category__in=["episode", "issue", "reservation"])
        .first()
    )
    if not r or not reason.strip() or len(reason) > 1500:
        raise PermissionDenied
    independent(user, c, r.participant)
    if action in ("manual", "unlock"):
        proof = r.data.get("proof_key")
        if (
            r.category != "reservation"
            or c.simulation_only
            or c.status not in ("active", "draft")
            or not c.synced
            or now() > c.end
            or not proof
            or c.lease
            and c.lease > now()
        ):
            raise PermissionDenied
        policy = c.policys.filter(effective__lte=now()).last()
        config = policy.config if policy else draft(c)
        if (policy.version if policy else 0) != r.data["rule_version"] or select_rule(
            config, r.data
        ) != r.data["rule"]:
            raise PermissionDenied
        if action == "manual" and (
            r.data.get("state") not in ("active", "pending")
            or not any(t["metric"] == "manual" for t in r.data["rule"]["conditions"])
        ):
            raise PermissionDenied
        if action == "unlock" and r.data.get("state") != "held":
            raise PermissionDenied
        if c.decisions.filter(key=proof, action=action).exists():
            raise PermissionDenied
        d = Decision.objects.create(
            contest=c,
            actor=user,
            key=proof,
            action=action,
            participant=r.participant,
            reason=reason,
            evidence={"reservation": r.key, "version": r.data["rule_version"], "rid": r.rid},
        )
        audit(c, user, "completion review", decision=d.pk, operation=action)
        return d
    if r.category == "reservation":
        if action not in ("accepted", "rejected"):
            raise PermissionDenied
    elif action not in REVIEW or action == "appealed":
        raise PermissionDenied
    if action in ("confirmed", "warning", "accepted") and (
        c.coverage != "sufficient" or c.status != "active"
    ):
        raise PermissionDenied
    if action == "warning" and (r.category != "episode" or r.state != "confirmed"):
        raise PermissionDenied
    policy = c.policys.filter(effective__lte=now()).last()
    evidence = {
        "rid": r.rid,
        "original": r.data.get("state"),
        "fingerprint": decision_fingerprint(r.data),
    }
    if action == "accepted":
        if r.data.get("state") != "completed" or not policy:
            raise PermissionDenied
        if c.simulation_only:
            raise PermissionDenied
        if r.data.get("rule_version", policy.version) != policy.version:
            policy = c.policys.filter(version=r.data["rule_version"], effective__lte=now()).first()
            if not policy:
                raise PermissionDenied
        if quality not in (None, ""):
            try:
                quality = int(quality)
            except (ValueError, TypeError):
                raise PermissionDenied from None
        else:
            quality = None
        proposal = score(policy.config, r.data, quality)
        if proposal is None:
            raise PermissionDenied
        evidence.update(version=policy.version, points=proposal, quality=quality)
    r.state = action
    r.save(update_fields=["state"])
    d = Decision.objects.create(
        contest=c,
        actor=user,
        key=digest,
        participant=r.participant,
        action=action,
        reason=reason,
        evidence=evidence,
    )
    audit(c, user, action, decision=d.pk, key=digest)
    return d


def rankings(c):
    policy = c.policys.filter(effective__lte=now()).last()
    if not policy or not (
        policy.config.get("points_new")
        or policy.config.get("points_development")
        or policy.config.get("scoring")
    ):
        return None
    totals = {}
    cap = policy.config.get("scoring", {}).get("max_points")
    credited = {}
    for r in c.records.filter(category="reservation", state="accepted"):
        decision = c.decisions.filter(key=r.key, action="accepted").first()
        value = decision.evidence.get("points", 0) if decision else 0
        if cap:
            ident = (r.participant, r.article)
            value = min(value, max(0, cap - credited.get(ident, 0)))
            credited[ident] = credited.get(ident, 0) + value
        totals[r.participant] = totals.get(r.participant, 0) + value
    return sorted(totals.items(), key=lambda x: (-x[1], x[0]))
