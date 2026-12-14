from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.timezone import now

from .access import independent
from .models import Audit, Contest, Decision
from .parsing import key


def decision_fingerprint(data):
    return key({k: v for k, v in data.items() if k not in ("duration", "observed_seconds")})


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
def decide(c, user, digest, action, reason):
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
        evidence.update(
            version=policy.version, points=policy.config.get("points_" + r.data["kind"], 0)
        )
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
        policy.config.get("points_new") or policy.config.get("points_development")
    ):
        return None
    totals = {}
    for r in c.records.filter(category="reservation", state="accepted"):
        decision = c.decisions.filter(key=r.key, action="accepted").first()
        value = decision.evidence.get("points", 0) if decision else 0
        totals[r.participant] = totals.get(r.participant, 0) + value
    return sorted(totals.items(), key=lambda x: (-x[1], x[0]))
