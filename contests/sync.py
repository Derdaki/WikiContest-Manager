"""Checkpoint one revision at a time. Publish only through a fenced transaction."""

import logging
import uuid
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils.timezone import now

from . import bot_flags, criteria, history
from .completion import criterion
from .engine import delta, replay
from .facts import sizes
from .models import Article, Contest, Notice, Person, Record, Revision, Run, Source
from .parsing import extract, key
from .wiki import Unavailable, Wiki, iso, stamp
from .workflow import decision_fingerprint

TRACKED = ("new", "development", "registration", "custom")
logger = logging.getLogger(__name__)


class Busy(Exception):
    pass


def notify(c, kind, detail, unique):
    Notice.objects.get_or_create(
        contest=c, key=key(kind, unique), defaults={"kind": kind, "message": detail[:500]}
    )


def discover(c, w, guard=None, quiet=False):
    pages, clipped = w.discover(list(dict.fromkeys(c.roots + [c.rules_title])), c.cap)
    with transaction.atomic():
        if guard:
            guard()
        for p in pages:
            pageid = p.get("pageid")
            source = c.sources.filter(pageid=pageid).first() if pageid else None
            if not source:
                source = c.sources.filter(title=p["title"]).first()
            if not source:
                source = Source(
                    contest=c, kind="rules" if p["title"] == c.rules_title else "pending"
                )
                if not quiet:
                    notify(c, "source", p["title"], pageid or p["title"])
            if source.pageid and pageid and pageid != source.pageid:
                source.issue = "Page identity changed"
                source.save()
                continue
            source.title = p["title"]
            source.pageid = pageid or source.pageid
            if not pageid:
                source.issue = "Missing page"
            source.save()
        c.clipped = clipped
        c.discovered = now()
        c.save(update_fields=["clipped", "discovered"])
    return len(pages)


@transaction.atomic
def purge_source(s):
    """Discard derived records when a previously visible page can no longer be read."""
    s.history.all().delete()
    s.snapshot = []
    s.last = None
    s.checked = None
    s.issue = "Unavailable revision"
    s.save()
    c = s.contest
    c.records.all().delete()
    Person.objects.filter(contest=c).delete()
    c.synced = None
    c.save(update_fields=["synced"])


def ingest(s, items, until, wiki=None, guard=None):
    previous = s.snapshot
    last = s.last
    for rev in items:
        rid = rev["revid"]
        text = rev.get("slots", {}).get("main", {}).get("content")
        if rid == last and text is not None and "texthidden" not in rev:
            continue
        if text is None or "texthidden" in rev:
            with transaction.atomic():
                if guard:
                    guard()
                purge_source(s)
            raise Unavailable("Unavailable revision")
        at = stamp(rev["timestamp"])
        if at > until:
            continue
        parent = rev.get("parentid", 0)
        gap = (
            "broken parent chain"
            if last and last != parent or not last and parent and at > s.contest.start
            else ""
        )
        if s.kind == "rules":
            current = []
            if last:
                notify(s.contest, "rules", s.title + " · " + str(last) + " → " + str(rid), rid)
        else:
            current = extract(text, s.parser, s.kind)
            if wiki is not None and s.kind == "new":
                from .reconcile import resolve_candidates

                resolve_candidates(wiki, s.pageid, rid, current, previous, until)
        changes = delta(previous, current)
        with transaction.atomic():
            if guard:
                guard()
            Revision.objects.get_or_create(
                source=s,
                rid=rid,
                defaults={"parent": parent, "at": at, "delta": changes, "gap": gap},
            )
            s.last = rid
            s.snapshot = current
            s.save(update_fields=["last", "snapshot"])
        previous = current
        last = rid
    s.issue = "" if last else "Missing history"
    s.checked = until
    with transaction.atomic():
        if guard:
            guard()
        s.save(update_fields=["checked", "issue"])


def inputs(c):
    result = []
    for rev in (
        Revision.objects.filter(source__contest=c, source__kind__in=TRACKED)
        .select_related("source")
        .order_by("at", "rid")
    ):
        s = rev.source
        threshold, basis = criterion(c, s)
        result.append(
            {
                "at": rev.at,
                "rid": rev.rid,
                "page": s.pageid,
                "kind": s.kind,
                "section": s.section,
                "min_bytes": threshold,
                "basis": basis,
                "gap": rev.gap,
                "delta": rev.delta,
            }
        )
    return result


def evaluate(c, end, policies=None):
    changes = [ch for ch in inputs(c) if ch["at"] <= end]
    facts = {x.title: x.facts for x in c.articles.all()}
    bot_flags.enrich(c, facts)
    aliases = {a: f["pageid"] for a, f in facts.items() if f.get("pageid")}
    if policies is None:
        policies = list(c.policys.values("version", "config", "effective"))
    private = policies == [] and c.status == "draft"
    draft = criteria.draft(c)
    if private and draft:
        policies = [{"config": draft, "version": 0, "effective": c.start}]
    approvals = [
        {"key": d.key, "user": d.participant, "at": d.at, "action": d.action}
        for d in c.decisions.filter(action__in=("manual", "unlock"), at__lte=end)
    ]
    result = replay(
        changes, policies, c.start, end, facts, aliases, confirmations=approvals, private=private
    )
    result["revisions"] = len(changes)
    return result


def materialize(c, result, until):
    statuses = {}
    records = []
    for x in c.decisions.order_by("id"):
        statuses[x.key] = x

    def put(category, r, when, state, ident):
        digest = key(category, ident)
        prior = statuses.get(digest)
        if prior and prior.evidence.get("fingerprint") == decision_fingerprint(r):
            state = prior.action
        records.append(
            Record(
                contest=c,
                key=digest,
                category=category,
                participant=r.get("user", ""),
                article=r.get("article", ""),
                at=stamp(when),
                rid=r.get("rid"),
                source_id_number=r.get("page"),
                state=state,
                data=r,
            )
        )
        return digest

    for r in result["reservations"]:
        put(
            "reservation",
            r,
            r["created"],
            r["state"],
            [r["page"], r["user"], r["article"], r["rid"]],
        )
    for i, r in enumerate(result["events"]):
        put(
            "event",
            r,
            r["at"],
            r["action"],
            [r["page"], r["rid"], r["user"], r["article"], r["action"], r["at"]],
        )
    for e in result["episodes"]:
        digest = put(
            "episode",
            e,
            e["start"],
            "pending",
            [e[k] for k in ("user", "start", "scope", "version", "rid", "limit")],
        )
        notify(c, "episode", e["scope"] + " · " + e["start"], digest)
    for r in result["issues"]:
        digest = put("issue", r, r["at"], "pending", r)
        notify(c, "issue", r["issue"], digest)
    for r in result["history_evidence"]:
        put("history", r, r["at"], "pending", r)
    latest = c.policys.filter(effective__lte=until).last()
    repeat = latest.config.get("repeat", 0) if latest else 0
    if repeat:
        for u, v in result["people"].items():
            if v["episodes"] >= repeat:
                notify(c, "repeat", u, [u, v["episodes"], latest.version])
    for r in result["reservations"]:
        if r["state"] == "expired":
            notify(c, "expired", r["article"], [r["rid"], r["article"]])
        if r["state"] == "pending" or r.get("review_required"):
            put(
                "issue",
                dict(
                    r,
                    issue=r.get(
                        "reason", "attribution_review" if r.get("review_required") else "unchecked"
                    ),
                ),
                r["created"],
                "pending",
                [r["page"], r["rid"], r["user"], r["article"]],
            )
    records = list({(x.category, x.key): x for x in records}.values())
    c.records.all().delete()
    Record.objects.bulk_create(records, batch_size=200)
    Person.objects.filter(contest=c).delete()
    Person.objects.bulk_create(
        [Person(contest=c, key=key(u), name=u, **d) for u, d in result["people"].items()]
    )
    approved = c.sources.filter(kind__in=TRACKED)
    pending = c.sources.filter(kind="pending").count()
    processed = approved.filter(issue="", checked__gte=until).count()
    indeterminate = sum(r["state"] == "pending" for r in result["reservations"])
    missing = approved.count() - processed
    gaps = len(result["gaps"])
    count = (
        len(result["issues"])
        + indeterminate
        + missing
        + gaps
        + pending
        + int(c.clipped)
        + result["duplicates"]
    )
    count += result["history_flags"] + sum(
        bool(r.get("review_required")) for r in result["reservations"]
    )
    if not approved.filter(kind__in=["new", "development", "custom"]).exists():
        count += 1
    if c.sources.filter(kind="rules", issue__gt="").exists():
        count += 1
    c.quality = {
        "slot_version": 2,
        "discovered": c.sources.count(),
        "approved": approved.count(),
        "processed": processed,
        "missing": missing,
        "unclassified": pending,
        "revisions": result["revisions"],
        "gaps": gaps,
        "ambiguous": len(result["issues"]),
        "repeated": sum(r.get("repeated", 0) for s in approved for r in s.snapshot),
        "corroborated": sum(bool(r.get("identity_rid")) for r in result["reservations"]),
        "unverified": indeterminate,
        "awaiting_checks": sum(
            r["state"] == "pending" and r.get("reason") in ("unchecked", "stale_evidence")
            for r in result["reservations"]
        ),
        "human_review": sum(
            r["state"] == "pending" and r.get("reason") not in ("unchecked", "stale_evidence")
            for r in result["reservations"]
        ),
        "before_assignment": sum(
            r.get("reason") == "before_assignment" for r in result["reservations"]
        ),
        "duplicates": result["duplicates"],
        "history_flags": result["history_flags"],
        "issues": count,
    }
    c.synced = until
    c.save(update_fields=["synced", "quality"])


def acquire(c):
    token = uuid.uuid4().hex
    if (
        not Contest.objects.filter(pk=c.pk)
        .filter(Q(lease=None) | Q(lease__lt=now()))
        .update(token=token, lease=now() + timedelta(minutes=30))
    ):
        raise Busy()
    c.refresh_from_db()
    return token


def run(c, w=None, fact_budget=0, refresh=False):
    token = acquire(c)
    until = min(c.end, now())
    job = Run.objects.create(contest=c)
    try:
        if until < c.start:
            raise ValueError("Contest has not started")
        w = w or Wiki(c.host)
        if (
            refresh
            or c.status == "active"
            and (not c.discovered or now() - c.discovered > timedelta(hours=6))
        ):
            discover(c, w)
        for s in c.sources.filter(kind__in=(*TRACKED, "rules")).order_by("id"):
            if not s.pageid:
                s.issue = "Missing page"
                s.save()
                continue
            try:
                ingest(s, w.revisions(s.pageid, c.start, until, s.last), until, w)
            except Unavailable as exc:
                if str(exc) == "Page unavailable":
                    purge_source(s)
                s.issue = str(exc)[:160]
                s.save(update_fields=["issue"])
                notify(c, "history", s.title, s.pageid)
            if not Contest.objects.filter(pk=c.pk, token=token).update(
                lease=now() + timedelta(minutes=30)
            ):
                raise Busy()
        if fact_budget:
            changes = inputs(c)
            titles = {r["article"] for ch in changes for r in ch["delta"]["put"] if ch["min_bytes"]}
            exclude_bots = {
                r["article"]
                for ch in changes
                if ch["basis"] == "nonbot"
                for r in ch["delta"]["put"]
            }
            requirements = criteria.needs(
                changes, [criteria.draft(c), *c.policys.values_list("config", flat=True)], until
            )
            titles.update(requirements)
            cache = {a.title: a for a in c.articles.all()}
            order = sorted(
                titles, key=lambda t: (t in cache, cache[t].checked if t in cache else c.start, t)
            )
            for t in order[:fact_budget]:
                if not Contest.objects.filter(pk=c.pk, token=token).update(
                    lease=now() + timedelta(minutes=30)
                ):
                    raise Busy()
                if t in requirements:
                    facts = history.read(
                        w, t, requirements[t], until, cache[t].facts if t in cache else None
                    )
                else:
                    facts = sizes(w, t, c.start, until)
                if t in exclude_bots and t not in requirements:
                    bot_flags.lookup(
                        w, facts, c.start, until, cache[t].facts if t in cache else None
                    )
                Article.objects.update_or_create(
                    contest=c,
                    key=key(t),
                    defaults={
                        "title": t,
                        "pageid": facts.get("pageid"),
                        "facts": facts,
                        "checked": min(until - timedelta(seconds=1), c.start)
                        if facts.get("building")
                        else until,
                    },
                )
        result = evaluate(c, until, [] if c.status == "draft" and criteria.draft(c) else None)
        with transaction.atomic():
            locked = Contest.objects.select_for_update().get(pk=c.pk)
            if locked.token != token or locked.config_version != c.config_version:
                raise Busy()
            materialize(c, result, until)
            job.status = "partial" if c.quality["issues"] else "ok"
            job.quality = c.quality
    except Exception as exc:
        job.status = "failed"
        job.detail = type(exc).__name__
        notify(c, "failure", job.detail, iso(until)[:10])
        raise
    finally:
        job.ended = now()
        job.save()
        Contest.objects.filter(pk=c.pk, token=token).update(lease=None, token="")
    return job
