"""Organizer-facing setup. Imports carry configuration only, never user roles or approvals."""

import json
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_POST

from . import presets
from .access import authorize, independent, names
from .analysis import LIVE, counts, request_work
from .engine import checked
from .forms import BASIS, KINDS, Parser, Setup
from .i18n import words
from .models import Analysis, Contest, Membership, SavedSetup
from .sync import TRACKED
from .wiki import address, link
from .workflow import audit

EDIT = ("owner", "organizer")


class Quick(forms.Form):
    basis = forms.ChoiceField(choices=[(k, k) for k in BASIS], initial="total", required=False)
    homepage = forms.URLField(max_length=1600, assume_scheme="https")
    combined = forms.IntegerField(required=False, min_value=0, max_value=1000)
    new = forms.IntegerField(required=False, min_value=0, max_value=1000)
    development = forms.IntegerField(required=False, min_value=0, max_value=1000)
    min_bytes = forms.IntegerField(required=False, min_value=0, max_value=1000000)
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    rules = forms.URLField(required=False, max_length=1600, assume_scheme="https")
    name = forms.CharField(required=False, max_length=150)

    def clean(self):
        d = super().clean()
        if self.errors:
            return d
        try:
            host, root = address(d["homepage"])
            if ":" not in root:
                raise ValueError
            great = host == "ar.wikipedia.org" and presets.protected(root)
            if great:
                root = presets.ROOT
                d["homepage"] = link(host, root)
            today = now().date()
            start = d["start"] or (
                date(2026, 12, 10) if great else (d["end"] or today) - timedelta(days=29)
            )
            end = d["end"] or (
                date(2027, 1, 30) if great else max(today, start) + timedelta(days=30)
            )
            rules = d["rules"] or (link(host, presets.RULES) if great else d["homepage"])
            d.update(
                name=d["name"] or root.split(":", 1)[-1][:150], start=start, end=end, rules=rules
            )
        except (ValueError, OverflowError):
            raise forms.ValidationError("Check the contest project URL.") from None
        return d


def setup_data(c):
    analysis = Analysis.objects.filter(contest=c).first()
    return {
        "schema": 2,
        "name": c.name,
        "homepage": c.home,
        "rules": link(c.host, c.rules_title),
        "extra": "\n".join(link(c.host, r) for r in c.roots[1:]),
        "language": c.language,
        "zone": c.zone,
        "interval": c.interval,
        "cap": c.cap,
        "start": str(c.start.astimezone(ZoneInfo(c.zone)).date()),
        "end": str((c.end - timedelta(seconds=1)).astimezone(ZoneInfo(c.zone)).date()),
        "preferences": analysis.preferences if analysis else {},
        "sources": list(
            c.sources.filter(kind__in=(*TRACKED, "rules")).values(
                "title", "section", "kind", "parser"
            )
        ),
    }


def validate(data):
    if (
        not isinstance(data, dict)
        or data.get("schema") != 2
        or set(data)
        - {
            "schema",
            "name",
            "homepage",
            "rules",
            "extra",
            "language",
            "zone",
            "interval",
            "cap",
            "start",
            "end",
            "preferences",
            "sources",
        }
    ):
        raise ValueError
    if any(
        type(v) is not (int if k in ("cap", "interval") else str)
        for k, v in data.items()
        if k in Setup.base_fields
    ):
        raise ValueError
    f = Setup({k: v for k, v in data.items() if k in Setup.base_fields})
    if not f.is_valid():
        raise ValueError
    d = f.cleaned_data
    prefs = data.get("preferences", {})
    if not isinstance(prefs, dict) or set(prefs) - {
        "global",
        "new",
        "development",
        "min_bytes",
        "basis",
        "blueprint",
    }:
        raise ValueError
    if (
        any(
            type(v) != int or not 0 <= v <= (1000000 if k == "min_bytes" else 1000)
            for k, v in prefs.items()
            if k not in ("basis", "blueprint")
        )
        or prefs.get("basis", "total") not in BASIS
    ):
        raise ValueError
    if "blueprint" in prefs:
        checked(prefs["blueprint"])
        if d["host"] == "ar.wikipedia.org" and any(
            presets.protected(t) for t in [*d["roots"], d["rules_title"]]
        ):
            raise ValueError
    sources = data.get("sources", [])
    if not isinstance(sources, list) or len(sources) > d["cap"]:
        raise ValueError
    clean = []
    seen = set()
    for row in sources:
        if not isinstance(row, dict) or set(row) != {"title", "section", "kind", "parser"}:
            raise ValueError
        title = row["title"]
        if (
            not isinstance(title, str)
            or title in seen
            or not any(
                title == r or title.startswith(r + "/") for r in [*d["roots"], d["rules_title"]]
            )
        ):
            raise ValueError
        seen.add(title)
        if address(link(d["host"], title))[1] != title:
            raise ValueError
        if (
            row["kind"] not in (*TRACKED, "rules")
            or not isinstance(row["section"], str)
            or len(row["section"]) > 100
        ):
            raise ValueError
        cfg = row["parser"]
        if (
            not isinstance(cfg, dict)
            or set(cfg) - set(Parser.base_fields)
            or "section" in cfg
            or any(type(v) not in (str, int, bool) for v in cfg.values())
        ):
            raise ValueError
        parsed = Parser({"mode": "list", **cfg})
        if not parsed.is_valid():
            raise ValueError
        clean.append({**row, "parser": parsed.cleaned_data if row["kind"] != "rules" else {}})
    return d, prefs, clean


@transaction.atomic
def create(user, data):
    settings, prefs, sources = validate(data)
    c = Contest.objects.create(**settings)
    Membership.objects.create(contest=c, user=user, role="owner")
    Analysis.objects.create(contest=c, preferences=prefs)
    for s in sources:
        c.sources.create(**s)
    audit(c, user, "private setup")
    request_work(c, user)
    return c


@login_required
def quick(request):
    names(request.user)
    t = words(request)
    saved = SavedSetup.objects.filter(user=request.user).order_by("-pk")
    form = Quick(
        request.POST if request.method == "POST" and not request.POST.get("import") else None
    )
    for k, field in form.fields.items():
        field.label = t["rules_url" if k == "rules" else k]
    form.fields["basis"].choices = [(k, t["basis_" + k]) for k in BASIS]
    if request.method == "POST":
        data = None
        try:
            if request.POST.get("import"):
                if request.POST.get("saved"):
                    data = get_object_or_404(saved, pk=int(request.POST["saved"])).data
                else:
                    upload = request.FILES.get("configuration")
                    if not upload or upload.size > 250000:
                        raise ValueError
                    data = json.loads(upload.read().decode("utf-8-sig"))
            elif form.is_valid():
                d = form.cleaned_data
                prefs = {
                    ("global" if k == "combined" else k): d[k]
                    for k in ("combined", "new", "development", "min_bytes")
                    if d[k]
                }
                if d.get("min_bytes"):
                    prefs["basis"] = d.get("basis") or "total"
                data = {k: str(d[k]) for k in ("name", "start", "end", "homepage", "rules")}
                data.update(
                    schema=2,
                    preferences=prefs,
                    language=request.session.get("language", "ar"),
                    cap=300,
                    interval=5,
                    zone="UTC",
                )
            if data is not None:
                c = create(request.user, data)
                return redirect("desk", c.pk, "overview")
            messages.error(request, t["bad_setup"])
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
            messages.error(request, t["bad_setup"])
    return render(request, "quick.html", {"form": form, "saved": saved})


@login_required
def config(request, pk):
    c = authorize(request, pk, EDIT).contest
    data = setup_data(c)
    if request.method == "POST":
        try:
            validate(data)
        except ValueError:
            messages.error(request, words(request)["bad_setup"])
            return redirect("desk", pk, "settings")
        SavedSetup.objects.create(user=request.user, name=c.name, data=data)
        messages.success(request, words(request)["template_saved"])
        return redirect("desk", pk, "settings")
    response = JsonResponse(data, json_dumps_params={"ensure_ascii": False, "indent": 2})
    response["Content-Disposition"] = 'attachment; filename="contest-v2.json"'
    return response


@login_required
@require_POST
def queue(request, pk):
    m = authorize(request, pk, EDIT)
    action = request.POST.get("action", "start")
    if action not in ("start", "pause", "resume", "cancel", "retry"):
        raise PermissionDenied
    request_work(m.contest, request.user, action)
    return redirect("desk", pk, "overview")


@login_required
def progress(request, pk):
    c = authorize(request, pk).contest
    a = get_object_or_404(Analysis, contest=c)
    return JsonResponse(
        {
            "phase": a.phase,
            "state": a.state,
            "next": a.next_run,
            "classified": a.progress.get("classified", 0),
            "candidates": a.progress.get("candidates", 0),
            "checked_sources": a.progress.get("processed", 0),
            "sources": a.progress.get("sources", 0),
            "review": a.progress.get("review", 0),
            "updated": a.updated,
            **counts(a),
        }
    )


@login_required
@require_POST
@transaction.atomic
def bulk(request, pk):
    authorize(request, pk, EDIT)
    c = Contest.objects.select_for_update().get(pk=pk)
    independent(request.user, c)
    if (
        c.status != "draft"
        or c.lease
        and c.lease > now()
        or Analysis.objects.filter(contest=c, state__in=LIVE).exists()
    ):
        raise PermissionDenied
    ids = request.POST.getlist("picked")
    kind = request.POST.get("kind")
    if kind not in KINDS or not ids or any(not i.isdecimal() or len(i) > 15 for i in ids):
        messages.error(request, words(request)["choose_rows"])
        return redirect("desk", pk, "sources")
    rows = list(c.sources.filter(pk__in=ids))
    if len(rows) != len(set(ids)):
        raise PermissionDenied
    if kind == "registration" and any(
        s.parser.get("status") and not s.parser.get("accepted") for s in rows
    ):
        messages.error(request, words(request)["confirm_marker"])
        return redirect("desk", pk, "sources")
    for s in rows:
        if s.kind != kind:
            s.kind = kind
            s.history.all().delete()
            s.snapshot = []
            s.checked = None
            s.last = None
            if kind in TRACKED and not s.parser:
                s.parser = {"mode": "list"}
            s.save()
    c.config_version += 1
    c.synced = None
    c.save(update_fields=["config_version", "synced"])
    audit(c, request.user, "bulk sources", count=len(rows), kind=kind)
    return redirect("desk", pk, "sources")
