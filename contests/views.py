from collections import Counter

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import DatabaseError, connection, transaction
from django.db.models import Count, Sum
from django.forms import HiddenInput
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_POST

from manager.oauth_registration import ready

from . import insights, presets
from .access import authorize, independent, names
from .analysis import LIVE, next_update, request_work
from .analysis import counts as work_counts
from .detection import EXCLUDED
from .forms import BASIS, KINDS, Parser, Rules, Setup
from .i18n import words
from .models import Analysis, Contest, Identity, Membership, Person, Policy, Source
from .parsing import extract
from .proposals import suggest
from .reports import report, select
from .sync import TRACKED, discover, evaluate, inputs
from .wiki import Unavailable, Wiki, address
from .workflow import REVIEW, audit, decide, rankings

EDIT = ("owner", "organizer")


def health(request):
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


def public(request, section="home"):
    if section not in ("home", "guide", "privacy", "about"):
        raise Http404
    return render(
        request,
        "public.html",
        {"section": section, "login_ready": ready(settings)},
    )


def language(request, lang):
    if lang in ("ar", "en", "fr"):
        request.session["language"] = lang
    return redirect("/contests/" if request.user.is_authenticated else "/")


@login_required
def directory(request):
    names(request.user)
    return render(
        request,
        "directory.html",
        {"contests": Contest.objects.filter(memberships__user=request.user).order_by("-pk")},
    )


def localized(request, form):
    t = words(request)
    for k, f in form.fields.items():
        if k in t:
            f.label = t["rules_url"] if k == "rules" else t[k]
    return form


@login_required
def setup(request):
    names(request.user)
    form = localized(request, Setup(request.POST if request.method == "POST" else None))
    if form.is_valid():
        with transaction.atomic():
            c = Contest.objects.create(**form.cleaned_data)
            Membership.objects.create(contest=c, user=request.user, role="owner")
            audit(c, request.user, "create")
        request.session["language"] = c.language
        try:
            discover(c, Wiki(c.host))
        except (Unavailable, ValueError):
            messages.error(request, words(request)["retry"])
        return redirect("desk", c.pk, "sources")
    return render(request, "setup.html", {"form": form})


def editable(request, c):
    independent(request.user, c)
    if (c.lease and c.lease > now()) or Analysis.objects.filter(contest=c, state__in=LIVE).exists():
        raise PermissionDenied


def changed(c, user, action, **details):
    c.config_version += 1
    c.save()
    audit(c, user, action, **details)


@login_required
@require_POST
def control(request, pk):
    m = authorize(request, pk, EDIT)
    c = m.contest
    op = request.POST.get("op")
    p = request.POST
    t = words(request)
    dest = "overview"
    if op == "discover":
        editable(request, c)
        try:
            discover(c, Wiki(c.host))
            audit(c, request.user, "discover")
        except (Unavailable, ValueError):
            messages.error(request, t["retry"])
        return redirect("desk", pk, "sources")
    if op == "add":
        editable(request, c)
        try:
            h, title = address(p["url"], c.host)
            _, pg = next(Wiki(h).info([title]))
            if not pg.get("pageid") or pg["ns"] <= 0:
                raise ValueError
            Source.objects.get_or_create(
                contest=c, pageid=pg["pageid"], defaults={"title": pg["title"]}
            )
            c.synced = None
            changed(c, request.user, "add", page=pg["pageid"])
        except (Unavailable, ValueError):
            messages.error(request, t["retry"])
        return redirect("desk", pk, "sources")
    with transaction.atomic():
        c = Contest.objects.select_for_update().get(pk=pk)
        if c.simulation_only and op in ("queued", "active", "paused", "archived", "appeals"):
            raise PermissionDenied
        if op == "duplicate":
            new = Contest.objects.get(pk=c.pk)
            new.pk = None
            new.name = c.name[:140] + " (copy)"
            new.synced = new.discovered = new.lease = None
            new.status = "draft"
            new.quality = {}
            new.token = ""
            new.config_version = 1
            new.save()
            Membership.objects.create(contest=new, user=request.user, role="owner")
            for s in c.sources.all():
                Source.objects.create(
                    contest=new,
                    title=s.title,
                    pageid=s.pageid,
                    kind=s.kind,
                    section=s.section,
                    parser=s.parser,
                )
            audit(new, request.user, "duplicate", original=c.pk)
            return redirect("desk", new.pk, "sources")
        if op == "appeals":
            if m.role != "owner":
                raise PermissionDenied
            c.appeals_enabled = not c.appeals_enabled
            changed(c, request.user, op, enabled=c.appeals_enabled)
            return redirect("desk", pk, "settings")
        if op == "role":
            if m.role != "owner" or p.get("role") not in (
                "organizer",
                "reviewer",
                "viewer",
                "remove",
            ):
                raise PermissionDenied
            target = get_object_or_404(Identity, subject=p["subject"])
            if target.user_id == request.user.pk:
                raise PermissionDenied
            if p["role"] == "remove":
                c.memberships.filter(user=target.user).delete()
            else:
                Membership.objects.update_or_create(
                    contest=c, user=target.user, defaults={"role": p["role"]}
                )
            changed(c, request.user, op, subject=target.subject, role=p["role"])
            return redirect("desk", pk, "settings")
        editable(request, c)
        if op == "classify":
            if c.status == "active":
                raise PermissionDenied
            diff = []
            for s in c.sources.all():
                old_config = s.parser
                k = p.get("kind" + str(s.pk), s.kind)
                if p.get("preset") and c.host == "ar.wikipedia.org" and c.roots[0] == presets.ROOT:
                    k, cfg = presets.arabic(s.title)
                    if k in TRACKED:
                        s.parser = cfg
                if k not in KINDS:
                    raise PermissionDenied
                if (
                    s.kind == "pending"
                    and k == "registration"
                    and s.parser.get("status")
                    and not s.parser.get("accepted")
                ):
                    marker = p.get("accept" + str(s.pk), "").strip()
                    if not marker or len(marker) > 90:
                        messages.error(request, t["confirm_marker"])
                        continue
                    s.parser = dict(s.parser, accepted=marker)
                if k != s.kind or old_config != s.parser:
                    diff.append([s.pk, s.kind, k])
                    s.kind = k
                    s.history.all().delete()
                    s.last = None
                    s.checked = None
                    s.snapshot = []
                    s.save()
            if diff:
                c.synced = None
            changed(c, request.user, op, changes=diff)
            dest = "sources"
        elif op in ("paused", "archived", "draft", "queued", "active"):
            if op in ("queued", "active") and (
                not c.sources.filter(kind__in=TRACKED).exists()
                or c.sources.filter(kind="pending").exists()
                or c.clipped
            ):
                messages.error(request, t["classify"])
                return redirect("desk", pk, "sources")
            if op == "queued" and hasattr(c, "analysis"):
                request_work(c, request.user)
                return redirect("desk", pk, "overview")
            if op == "active" and c.policys.exists():
                proposed = getattr(getattr(c, "analysis", None), "preferences", {}).get("blueprint")
                if proposed and proposed != c.policys.last().config:
                    raise PermissionDenied
            if op == "active" and (
                not c.policys.exists()
                or not c.synced
                or c.quality.get("missing")
                or c.quality.get("gaps")
            ):
                messages.error(request, t["validate"])
                return redirect("desk", pk, "quality")
            c.status = op
            changed(c, request.user, op)
            if op == "active" and hasattr(c, "analysis"):
                request_work(c, request.user)
        else:
            raise PermissionDenied
    return redirect("desk", pk, dest)


@login_required
def parser(request, pk, sid):
    m = authorize(request, pk, EDIT)
    c = m.contest
    s = get_object_or_404(c.sources, pk=sid, kind__in=TRACKED)
    form = localized(
        request,
        Parser(
            request.POST if request.method == "POST" else None,
            initial={**s.parser, "section": s.section},
        ),
    )
    form.fields["basis"].choices = [(k, words(request)["basis_" + k]) for k in BASIS]
    if c.simulation_only and s.kind == "new":
        form.initial.update(min_bytes=4000, basis="nonbot")
        form.fields["basis"].disabled = form.fields["min_bytes"].disabled = True
    if s.kind != "new":
        form.fields["basis"].widget = form.fields["min_bytes"].widget = HiddenInput()
    ctx = {"c": c, "section": "sources", "form": form, "source": s}
    if form.is_valid():
        cfg = form.cleaned_data
        section = cfg.pop("section", "")
        if s.kind != "new":
            cfg.pop("basis", None)
            cfg.pop("min_bytes", None)
        try:
            rev = next(Wiki(c.host).read(s.pageid, rvlimit=1))
            raw = rev["slots"]["main"]["content"]
            rows = extract(raw, cfg, s.kind)
            ctx.update(raw=raw[:50000], rows=rows[:100], total=len(rows), rid=rev["revid"])
            if request.POST.get("save"):
                with transaction.atomic():
                    c = Contest.objects.select_for_update().get(pk=c.pk)
                    editable(request, c)
                    if c.status == "active":
                        raise PermissionDenied
                    s.parser = cfg
                    s.section = section
                    s.last = None
                    s.snapshot = []
                    s.checked = None
                    s.history.all().delete()
                    s.save()
                    c.synced = None
                    changed(c, request.user, "parser", source=s.pk, parser=cfg, section=section)
                return redirect("desk", pk, "sources")
        except (Unavailable, KeyError, ValueError, StopIteration):
            messages.error(request, words(request)["retry"])
    return render(request, "parser.html", ctx)


@login_required
def policy(request, pk):
    m = authorize(request, pk, EDIT)
    c = m.contest
    sections = (
        c.sources.filter(kind__in=TRACKED)
        .exclude(section="")
        .order_by("section")
        .values_list("section", flat=True)
        .distinct()
    )
    work = Analysis.objects.filter(contest=c).first()
    defaults = dict(work.preferences) if work else {}
    saved = c.policys.last()
    if saved:
        defaults.update(saved.config)
    blueprint = defaults.get("blueprint", {})
    if blueprint and not c.simulation_only:
        defaults.update(blueprint)
    defaults["combined"] = defaults.get("global", None)
    for i, name in enumerate(sections):
        defaults["s" + str(i)] = defaults.get("sections", {}).get(name)
    form = localized(
        request,
        Rules(
            request.POST if request.method == "POST" else None, sections=sections, initial=defaults
        ),
    )
    ctx = {
        "c": c,
        "form": form,
        "section": "rules",
        "edit": True,
        "work": work,
        "advanced": bool(blueprint),
        "proposals": work.suggestions if work else [],
        "great": c.simulation_only,
    }
    if request.GET.get("suggest"):
        try:
            ctx["proposals"] = suggest(c)
        except (Unavailable, StopIteration, KeyError):
            messages.error(request, words(request)["retry"])
    if form.is_valid():
        try:
            cfg = form.config()
            if not c.simulation_only:
                cfg.update(
                    {
                        k: defaults[k]
                        for k in ("plans", "pools", "custom", "scoring")
                        if k in defaults
                    }
                )
        except ValueError:
            form.add_error(None, words(request)["validate"])
        else:
            if request.POST.get("save") and blueprint:
                return redirect("builder", pk)
            if request.POST.get("save"):
                with transaction.atomic():
                    c = Contest.objects.select_for_update().get(pk=pk)
                    editable(request, c)
                    if c.simulation_only:
                        raise PermissionDenied
                    if not form.cleaned_data["confirm"] or not form.cleaned_data["evidence"]:
                        form.add_error(None, words(request)["confirm"])
                    else:
                        v = c.policys.count() + 1
                        Policy.objects.create(
                            contest=c,
                            config=cfg,
                            version=v,
                            effective=c.start if v == 1 else now(),
                            actor=request.user,
                            evidence=form.cleaned_data["evidence"],
                        )
                        c.synced = None
                        c.status = "draft"
                        changed(c, request.user, "rules", version=v)
                        return redirect("desk", pk, "quality")
            else:
                simulated = evaluate(
                    c,
                    c.synced or min(now(), c.end),
                    [{"config": cfg, "version": 0, "effective": c.start}],
                )
                prior = dict(Person.objects.filter(contest=c).values_list("name", "episodes"))
                ctx.update(insights.paged(request, simulated["episodes"]))
                ctx.update(
                    simulated=True,
                    changes=[
                        (u, prior.get(u, 0), x["episodes"])
                        for u, x in simulated["people"].items()
                        if prior.get(u, 0) != x["episodes"]
                    ],
                    total=len(simulated["episodes"]),
                )
    return render(request, "rules.html", ctx)


@login_required
def desk(request, pk, section="overview"):
    m = authorize(request, pk)
    c = m.contest
    ctx = {
        "c": c,
        "m": m,
        "edit": m.role in EDIT,
        "review": m.role != "viewer",
        "section": section,
        "policy": c.policys.last(),
        "report_types": ["people", "reservation", "episode", "event", "issue", "quality", "scores"],
        "great": c.simulation_only,
    }
    work = Analysis.objects.filter(contest=c).first()
    prefs = work.preferences if work else {}
    ctx.update(
        work=work,
        working=bool(work and work.state in LIVE),
        next_time=(work.next_run if work and work.state in LIVE else next_update(c)),
        stats=work_counts(work) if work else {},
        variants=insights.scenarios(c, prefs),
        unresolved=c.sources.filter(kind="pending").count(),
    )
    if (
        section in ("overview", "quality", "sources", "episode")
        and c.synced
        and "human_review" not in c.quality
    ):
        # V1 snapshots remain immutable. Explain them without re-running history.
        reasons = c.records.filter(category="reservation", state="pending").values_list(
            "data", flat=True
        )
        waiting = sum(r.get("reason") in ("unchecked", "stale_evidence") for r in reasons)
        c.quality.update(
            awaiting_checks=waiting, human_review=max(0, c.quality.get("unverified", 0) - waiting)
        )
        if not work and section != "episode":
            titles = {
                r["article"]
                for ch in inputs(c)
                if ch["min_bytes"] and ch["at"] <= c.synced
                for r in ch["delta"]["put"]
                if r.get("article")
            }
            checked = len(
                titles.intersection(
                    c.articles.filter(checked__gte=c.synced).values_list("title", flat=True)
                )
            )
            ctx["stats"] = {
                "total": len(titles),
                "checked": checked,
                "remaining": len(titles) - checked,
                "failed": 0,
            }
    private = m.role in EDIT and c.synced and not ctx["policy"]
    if private:
        mode = request.GET.get("scenario")
        ctx["sim_mode"] = mode if mode in ctx["variants"] else next(iter(ctx["variants"]))
        limits = ctx["variants"][ctx["sim_mode"]]
    projection = None
    if private and section in ("overview", "people", "profile", "reservation"):
        projection = insights.snapshot(c, limits)
        if section == "overview":
            states = Counter(r["state"] for r in projection["reservations"])
            waiting = sum(
                r["state"] == "pending" and r.get("reason") in ("unchecked", "stale_evidence")
                for r in projection["reservations"]
            )
            c.quality.update(
                unverified=states["pending"],
                awaiting_checks=waiting,
                human_review=states["pending"] - waiting,
            )
    if section in ("overview", "quality"):
        ctx["uncertain"] = c.sources.filter(kind="pending").order_by("title")[:4]
    if section == "sources":
        if m.role not in EDIT:
            raise PermissionDenied
        src = list(c.sources.order_by("title"))
        for s in src:
            s.meta = work.detected.get(str(s.pk), {}) if work else {}
            s.excluded = s.kind in EXCLUDED
        src.sort(key=lambda s: (s.excluded, s.kind != "pending", s.kind not in TRACKED))
        ctx.update(
            sources=src,
            hidden_count=sum(s.excluded for s in src),
            kinds=[(k, words(request)[k]) for k in KINDS],
        )
    elif section == "reports":
        ctx.update(ranks=rankings(c))
    elif section == "profile":
        person = get_object_or_404(Person, contest=c, name=request.GET.get("person", ""))
        items = c.records.select_related("contest").filter(participant=person.name)
        if private:
            insights.apply_person(person, projection)
            ctx["private_cases"] = [e for e in projection["episodes"] if e["user"] == person.name]
            ctx["private_history"] = [e for e in projection["events"] if e["user"] == person.name]
        profile_rows = items.filter(category="reservation").order_by("state", "article")
        if projection:
            profile_rows = insights.project_reservations(profile_rows, projection)
        ctx.update(
            person=person,
            decisions=c.decisions.filter(participant=person.name),
            profile_rows=profile_rows,
            profile_cases=items.filter(category="episode").order_by("-at"),
            profile_history=items.filter(category="event").order_by("at", "pk"),
        )
    elif section in ("people", "episode", "event", "reservation", "issue"):
        if section == "episode" and m.role in EDIT and c.synced:
            scenario = request.GET.get(
                "scenario", "" if ctx["policy"] else next(iter(ctx["variants"]))
            )
            if scenario in ctx["variants"]:
                ctx.update(
                    scenario=scenario, **insights.pages(request, c, ctx["variants"][scenario])
                )
        rows = select(c, section, request.GET, projection)
        if request.GET.get("person"):
            person = get_object_or_404(Person, contest=c, name=request.GET["person"])
            ctx.update(person=person, decisions=c.decisions.filter(participant=person.name))
        ctx.update(
            pg=Paginator(rows, 30).get_page(request.GET.get("page")),
            states=REVIEW[:-1],
            tracked=c.sources.filter(kind__in=TRACKED),
        )
    elif section == "overview":
        people = Person.objects.filter(contest=c)
        ctx.update(
            registered=people.filter(registered=True).count(),
            active=people.aggregate(n=Sum("active"))["n"] or 0,
            total=c.records.filter(category="reservation").count(),
            episodes=c.records.filter(category="episode").count(),
            confirmed=c.records.filter(category="episode", state="confirmed").count(),
            pending=c.records.filter(category="issue", state="pending").count(),
            latest=c.records.filter(category="event")
            .select_related("contest")
            .order_by("-at", "-id")[:8],
            counts=c.records.filter(category="reservation").values("state").annotate(n=Count("pk")),
        )
        if projection:
            ctx.update(
                active=sum(p["active"] for p in projection["people"].values()),
                episodes=len(projection["episodes"]),
                counts=[{"state": k, "n": n} for k, n in states.items()],
            )
    elif section == "settings":
        if m.role not in EDIT:
            raise PermissionDenied
        ctx.update(audits=c.audits.order_by("-at")[:50])
    elif section == "scores":
        ctx.update(ranks=rankings(c))
    elif section == "notices":
        ctx.update(pg=Paginator(c.notices.order_by("-at"), 50).get_page(request.GET.get("page")))
    elif section == "quality":
        ctx.update(
            tracked=c.sources.filter(kind__in=TRACKED),
            flags=Paginator(
                c.records.filter(category="history").select_related("contest").order_by("at", "pk"),
                30,
            ).get_page(request.GET.get("page")),
        )
    else:
        raise Http404
    return render(request, "desk.html", ctx)


@login_required
@require_POST
def review(request, pk):
    m = authorize(request, pk, (*EDIT, "reviewer"))
    decide(
        m.contest,
        request.user,
        request.POST.get("key"),
        request.POST.get("action"),
        request.POST.get("reason", ""),
        request.POST.get("quality"),
    )
    if request.POST.get("action") in ("manual", "unlock"):
        messages.success(request, words(request)["manual_saved"])
    return redirect(
        "desk",
        pk,
        request.POST.get("section", "episode")
        if request.POST.get("section") in ("episode", "issue", "reservation")
        else "episode",
    )


@login_required
def output(request, pk, section, fmt="json"):
    restricted = section in ("config", "decisions") or (
        section in ("episode", "people", "reservation") and request.GET.get("scenario")
    )
    m = authorize(request, pk, EDIT if restricted else (*EDIT, "reviewer"))
    return report(request, m.contest, section, fmt)
