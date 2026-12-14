"""Private, checkpointed analysis. The existing Toolforge schedule consumes this queue."""

import time
import uuid
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.utils.timezone import now

from . import bot_flags, criteria, history
from .detection import classify, preliminary
from .facts import sizes
from .models import Analysis, Article, Contest, Run
from .parsing import key
from .proposals import proposals
from .sync import (
    TRACKED,
    Busy,
    discover,
    evaluate,
    ingest,
    inputs,
    materialize,
    notify,
    purge_source,
)
from .wiki import Unavailable, Wiki
from .workflow import audit

LIVE = ("queued", "running", "backoff")
HISTORY = (*TRACKED, "rules")
SLICE = 190
BATCH = 100


class YieldSlice(Exception):
    pass


def next_update(c):
    if c.status != "active" or c.simulation_only or c.synced and c.synced >= c.end:
        return None
    return max(c.start, c.synced + timedelta(minutes=c.interval) if c.synced else c.start)


@transaction.atomic
def request_work(c, user, action="start", automatic=False):
    c = Contest.objects.select_for_update().get(pk=c.pk)
    if c.status not in ("draft", "active") or c.simulation_only and c.status != "draft":
        raise PermissionDenied
    if automatic:
        if c.status != "active" or c.simulation_only or not c.policys.exists():
            raise PermissionDenied
    elif not c.memberships.filter(user=user, role__in=["owner", "organizer"]).exists():
        raise PermissionDenied
    a, _ = Analysis.objects.select_for_update().get_or_create(contest=c)
    if action in ("pause", "cancel"):
        if a.state not in LIVE and not (
            action == "cancel" and a.state in ("paused", "review", "failed")
        ):
            return False
        a.state = "paused" if action == "pause" else "cancelled"
        a.next_run = None
        if a.run_id:
            Run.objects.filter(pk=a.run_id).update(status=a.state, ended=now())
    elif action in ("resume", "retry"):
        if a.state not in ("failed", "paused", "review", "partial"):
            return False
        if a.state == "partial" and not a.failures:
            return False
        if a.failures:
            a.failures = {}
        if a.state == "partial":
            a.phase = "articles"
        a.state = "queued"
        a.problem = ""
        a.next_run = now()
        a.progress["attempts"] = 0
        a.run = None
    elif action == "start":
        if a.state in LIVE or automatic and a.state not in ("idle", "done", "partial"):
            return False
        if c.lease and c.lease > now():
            return False
        a.requested_by = user
        a.state = "queued"
        a.phase = (
            "discover"
            if not automatic or not c.discovered or c.discovered < now() - timedelta(hours=6)
            else "history"
        )
        a.problem = ""
        a.progress = {}
        a.failures = {}
        a.next_run = max(c.start, now())
        a.target = min(c.end, a.next_run)
        a.run = None
        if c.start > now():
            a.target = None
            if a.phase == "discover":
                a.next_run = now()
    else:
        raise PermissionDenied
    a.request_id = uuid.uuid4().hex
    a.updated = now()
    a.save()
    if not automatic:
        audit(c, user, "analysis " + action)
    return True


def counts(a):
    progress = a.progress
    total = progress.get("total", 0)
    checked = progress.get("checked", 0)
    failed = len(a.failures)
    return {
        "total": total,
        "checked": checked,
        "failed": failed,
        "remaining": max(0, total - checked - failed),
        "percent": int(100 * checked / total) if total else 0,
    }


def take(pk):
    with transaction.atomic():
        c = Contest.objects.select_for_update().get(pk=pk)
        a = Analysis.objects.select_for_update().get(contest=c)
        if (
            a.state not in LIVE
            or a.next_run
            and a.next_run > now()
            or c.lease
            and c.lease > now()
            or c.status not in ("draft", "active")
            or c.simulation_only
            and c.status != "draft"
        ):
            raise Busy()
        if (
            a.requested_by_id
            and not c.memberships.filter(
                user_id=a.requested_by_id, role__in=("owner", "organizer")
            ).exists()
        ):
            a.state = "cancelled"
            a.save(update_fields=["state"])
            raise Busy()
        c.lease = now() + timedelta(minutes=8)
        c.token = uuid.uuid4().hex
        c.save(update_fields=["lease", "token"])
        if not a.target and c.start <= now():
            a.target = min(now(), c.end)
        if not a.run_id:
            a.run = Run.objects.create(contest=c)
        a.state = "running"
        a.updated = now()
        a.save()
        return a


def process(pk, wiki=None, batch=BATCH, seconds=SLICE):
    a = take(pk)
    c = a.contest
    token = c.token
    generation = a.request_id
    deadline = time.monotonic() + seconds
    w = wiki or Wiki(c.host)

    def guard():
        # Always lock contest then queue item, including during each revision commit.
        row = Contest.objects.select_for_update().get(pk=c.pk)
        if row.token != token or row.config_version != c.config_version or row.status != c.status:
            raise Busy()
        if (
            not Analysis.objects.select_for_update()
            .filter(pk=a.pk, state="running", request_id=generation)
            .exists()
        ):
            raise Busy()
        if row.lease < now() + timedelta(minutes=4):
            Contest.objects.filter(pk=c.pk).update(lease=now() + timedelta(minutes=8))

    def quota():
        if time.monotonic() >= deadline:
            raise YieldSlice()
        if not Analysis.objects.filter(pk=a.pk, state="running", request_id=generation).exists():
            raise Busy()

    def save():
        a.updated = now()
        fields = ["updated", "state", "phase", "next_run", "problem", "failures", "progress"]
        if a.phase in ("classify", "history"):
            fields += ["detected", "suggestions"]
        a.save(update_fields=fields)
        if a.state not in LIVE:
            Run.objects.filter(pk=a.run_id).update(
                status=a.state, ended=a.updated, quality=c.quality, detail=a.problem
            )

    @transaction.atomic
    def checkpoint(phase):
        guard()
        if phase != a.phase:
            a.progress["attempts"] = 0
        a.phase = phase
        save()

    def limited(iterator, source):
        for item in iterator:
            quota()
            if source.kind == "rules" and item.get("revid") != source.last:
                body = item.get("slots", {}).get("main", {}).get("content", "")
                if body and "texthidden" not in item:
                    rid = item["revid"]
                    a.suggestions = [v for v in a.suggestions if v[3] not in (source.last, rid)]
                    a.suggestions.extend([*v, rid] for v in list(proposals(body[:65000]))[:20])
                    a.suggestions = a.suggestions[-40:]
            yield item

    def work():
        if a.phase == "discover":
            discover(c, w, guard=guard, quiet=True)
            checkpoint("classify")
        if a.phase == "classify":
            pending = [
                s
                for s in c.sources.order_by("pk")
                if str(s.pk) not in a.detected and s.kind in ("pending", "rules")
            ]
            a.progress["candidates"] = c.sources.count()
            a.progress["classified"] = a.progress["candidates"] - len(pending)
            for s in pending:
                quota()
                given, _why = preliminary(c, s.title)
                body = ""
                rid = None
                if s.pageid and (given is None or given in HISTORY):
                    try:
                        rev = next(w.read(s.pageid, rvlimit=1), None)
                        if rev:
                            rid = rev["revid"]
                            body = rev.get("slots", {}).get("main", {}).get("content", "")
                    except Unavailable as exc:
                        if str(exc) != "Page unavailable":
                            raise
                k, cfg, meta = classify(c, s, body)
                if not s.pageid and k in HISTORY:
                    k = "pending"
                if rid and (k == "rules" or s.title == c.rules_title or s.title in c.roots):
                    a.suggestions = [v for v in a.suggestions if v[3] != rid]
                    a.suggestions.extend([*v, rid] for v in list(proposals(body[:65000]))[:20])
                    a.suggestions = a.suggestions[-40:]
                with transaction.atomic():
                    guard()
                    s.kind = k
                    s.section = s.leaf[:100]
                    s.parser = cfg
                    s.save(update_fields=["kind", "section", "parser"])
                    a.detected[str(s.pk)] = dict(meta, rid=rid)
                    a.progress["attempts"] = 0
                    a.progress["classified"] += 1
                    if k == "pending" or k in TRACKED:
                        notify(
                            c,
                            "uncertain" if k == "pending" else "source",
                            s.title,
                            s.pageid or s.title,
                        )
                    save()
            checkpoint("history")
        if a.phase == "history":
            sources = c.sources.filter(kind__in=HISTORY)
            if not sources.filter(kind__in=("new", "development", "custom")).exists():
                with transaction.atomic():
                    guard()
                    a.state = "review"
                    a.problem = "no_sources"
                    a.next_run = None
                    save()
                return
            if not a.target:
                a.next_run = c.start
                raise YieldSlice()
            a.progress["sources"] = sources.count()
            a.progress["processed"] = sources.filter(checked__gte=a.target).count()
            for s in sources.filter(Q(checked=None) | Q(checked__lt=a.target)).order_by("pk"):
                quota()
                try:
                    if not s.pageid:
                        raise Unavailable("Page unavailable")
                    ingest(
                        s,
                        limited(w.revisions(s.pageid, c.start, a.target, s.last), s),
                        a.target,
                        w,
                        guard,
                    )
                except Unavailable as exc:
                    if str(exc) not in ("Page unavailable", "Unavailable revision"):
                        raise
                    with transaction.atomic():
                        guard()
                        if str(exc) == "Page unavailable":
                            purge_source(s)
                        s.issue = "Unavailable revision"
                        s.checked = a.target
                        s.save(update_fields=["issue", "checked"])
                        notify(c, "history", s.title, s.pageid)
                a.progress["attempts"] = 0
                a.progress["processed"] += 1
                checkpoint("history")
            checkpoint("articles")
        if a.phase == "articles":
            changes = inputs(c)
            exclude_bots = {
                r["article"]
                for ch in changes
                if ch["basis"] == "nonbot" and ch["min_bytes"] and ch["at"] <= a.target
                for r in ch["delta"]["put"]
            }
            titles = {
                r["article"]
                for ch in changes
                if ch["min_bytes"] and ch["at"] <= a.target
                for r in ch["delta"]["put"]
                if r.get("article")
            }
            configs = [criteria.draft(c), *c.policys.values_list("config", flat=True)]
            requirements = criteria.needs(changes, configs, a.target)
            titles.update(requirements)
            complete = set()
            for title, stored in c.articles.filter(checked__gte=a.target).values_list(
                "title", "facts"
            ):
                if title not in titles:
                    continue
                if title in requirements and not history.covers(stored, requirements[title]):
                    continue
                complete.add(title)
            incomplete = False
            todo = sorted(t for t in titles - complete if key(t) not in a.failures)
            a.progress.update(total=len(titles), checked=len(complete))
            checkpoint("articles")
            titles_to_check = todo[:batch]
            previous = dict(
                c.articles.filter(
                    key__in=[
                        key(t) for t in titles_to_check if t in exclude_bots or t in requirements
                    ]
                ).values_list("title", "facts")
            )
            if previous:
                bot_flags.enrich(c, previous)
            for title in titles_to_check:
                quota()
                try:
                    if title in requirements:
                        facts = history.read(
                            w, title, requirements[title], a.target, previous.get(title)
                        )
                    else:
                        facts = sizes(w, title, c.start, a.target)
                    if title in exclude_bots and title not in requirements:
                        bot_flags.lookup(w, facts, c.start, a.target, previous.get(title))
                except Unavailable as exc:
                    if getattr(exc, "retry_after", 0) or "Retry" in str(exc):
                        raise
                    a.failures[key(title)] = "fetch_failed"
                else:
                    with transaction.atomic():
                        guard()
                        Article.objects.update_or_create(
                            contest=c,
                            key=key(title),
                            defaults={
                                "title": title,
                                "pageid": facts.get("pageid"),
                                "facts": facts,
                                "checked": min(a.target - timedelta(seconds=1), c.start)
                                if facts.get("building")
                                else a.target,
                            },
                        )
                        if facts.get("building"):
                            incomplete = True
                        else:
                            a.progress["checked"] += 1
                        a.progress["attempts"] = 0
                        save()
                    continue
                checkpoint("articles")
            if incomplete or len(todo) > batch:
                raise YieldSlice()
            checkpoint("publish")
        if a.phase == "publish":
            quota()
            # An unapproved draft cannot emit episodes, notices or sanctions from a policy.
            result = evaluate(c, a.target, [] if c.status == "draft" else None)
            with transaction.atomic():
                guard()
                materialize(c, result, a.target)
                a.state = "partial" if c.clipped or c.quality["issues"] or a.failures else "done"
                a.problem = "fetch_failed" if a.failures else ""
                a.next_run = next_update(c)
                a.progress["review"] = c.quality["human_review"]
                a.progress["waiting"] = c.quality["awaiting_checks"]
                save()

    try:
        try:
            work()
        except YieldSlice:
            with transaction.atomic():
                guard()
                a.state = "queued"
                a.next_run = max(a.next_run or now(), now())
                save()
        except Busy:
            raise
        except Exception as exc:  # noqa: BLE001 - isolate each job and return only a safe error category
            with transaction.atomic():
                guard()
                n = a.progress.get("attempts", 0) + 1
                a.progress["attempts"] = n
                a.state = "backoff" if isinstance(exc, Unavailable) and n <= 4 else "failed"
                a.problem = "api_wait" if isinstance(exc, Unavailable) else "work_error"
                a.next_run = (
                    now()
                    + timedelta(seconds=max(300 * 2 ** (n - 1), getattr(exc, "retry_after", 0)))
                    if a.state == "backoff"
                    else None
                )
                if a.state == "failed":
                    notify(c, "failure", a.problem, generation)
                save()
        return a
    finally:
        Contest.objects.filter(pk=c.pk, token=token).update(lease=None, token="")


def drain():
    # Existing cron schedule drives both manual work and automatic approved refreshes.
    for c in Contest.objects.filter(status="active", start__lte=now()):
        due = next_update(c)
        if due and due <= now() and c.policys.exists():
            request_work(c, None, automatic=True)
    cutoff = time.monotonic() + 900
    ids = (
        Analysis.objects.filter(state__in=LIVE)
        .filter(Q(next_run=None) | Q(next_run__lte=now()))
        .order_by("updated")
        .values_list("contest_id", flat=True)
    )
    for pk in list(ids):
        if time.monotonic() > cutoff:
            break
        try:
            process(pk)
        except Busy:
            continue
