"""Private completion builder and explicit handoff to versioned policies."""

from copy import deepcopy

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.timezone import now

from . import criteria
from .access import authorize
from .analysis import LIVE
from .engine import checked
from .i18n import words
from .models import Analysis, Contest, Policy
from .parsing import normalize
from .views import EDIT, changed, editable


class Plan(forms.Form):
    scope = forms.ChoiceField(choices=[(x, x) for x in criteria.SCOPE])
    category = forms.ChoiceField(choices=[(x, x) for x in criteria.KINDS], required=False)
    section = forms.ChoiceField(required=False)
    article = forms.CharField(max_length=255, required=False)
    logic = forms.ChoiceField(choices=[("all", "all"), ("any", "any")])
    limit = forms.IntegerField(min_value=0, max_value=1000, required=False)
    hours = forms.IntegerField(min_value=0, max_value=10000, required=False)
    auto = forms.BooleanField(initial=True, required=False)
    expire_release = forms.BooleanField(required=False)
    evidence = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, sections, t, **kw):
        super().__init__(*args, **kw)
        self.fields["section"].choices = [("", "—")] + [(s, s) for s in sections]
        for k in ("scope", "category", "logic"):
            self.fields[k].choices = [(v, t[v]) for v, _ in self.fields[k].choices]
        self.pairs = []
        for i in range(6):
            opts = [(metric, t[metric]) for metric in criteria.METRICS]
            if i:
                opts.insert(0, ("", "—"))
            m = "metric" + str(i)
            n = "threshold" + str(i)
            self.fields[m] = forms.ChoiceField(choices=opts, label=t["method"], required=not i)
            self.fields[n] = forms.IntegerField(
                min_value=1, max_value=10000000, label=t["threshold"], required=False
            )
            self.pairs.append((self[m], self[n]))
        for k, f in self.fields.items():
            f.label = t.get(k, f.label)

    def apply(self, config):
        d = self.cleaned_data
        scope = d["scope"]
        target = {
            "contest": "",
            "type": d["category"],
            "section": d["section"],
            "article": normalize(d["article"]),
        }[scope]
        if scope != "contest" and not target:
            raise ValueError
        terms = []
        for i in range(6):
            m = d["metric" + str(i)]
            if m:
                terms.append(
                    {
                        "metric": m,
                        "threshold": 1 if m in ("marker", "manual") else d["threshold" + str(i)],
                    }
                )
        plan = {
            "target": target,
            "conditions": terms,
            "hours": d["hours"] or 0,
            **{k: d[k] for k in ("scope", "auto", "expire_release", "logic", "evidence")},
        }
        replace(config, "plans", plan, ("scope", "target"))
        if d["limit"] is not None:
            if scope == "section":
                sections = config.setdefault("sections", {})
                if d["limit"]:
                    sections[target] = d["limit"]
                else:
                    sections.pop(target, None)
            elif scope != "article":
                config[target or "global"] = d["limit"]


def replace(config, k, row, keys):
    config[k] = [prev for prev in config.get(k, []) if any(prev[x] != row[x] for x in keys)] + [row]


def current(c, work):
    saved = c.policys.last()
    if work and work.preferences.get("blueprint"):
        return deepcopy(work.preferences["blueprint"])
    if saved:
        return deepcopy(saved.config)
    return {
        k: v
        for k, v in (work.preferences if work else {}).items()
        if k in ("global", "new", "development")
    }


def update(config, request, form, sections):
    p = request.POST
    action = p.get("op")
    if action == "plan":
        if not form.is_valid():
            raise ValueError
        form.apply(config)
    elif action == "pool":
        selected = p.getlist("pool_sections")
        if set(selected) - set(sections):
            raise ValueError
        replace(
            config,
            "pools",
            {
                "sections": selected,
                "limit": int(p.get("pool_limit", "")),
                "name": p.get("pool_name", "").strip(),
            },
            ("name",),
        )
    elif action == "scoring":
        config["scoring"] = {k: int(p[k]) for k in criteria.SCORE_KEYS if p.get(k)}
    elif action in ("remove_plan", "remove_pool"):
        group = "plans" if action == "remove_plan" else "pools"
        index = int(p.get("index", ""))
        if not 0 <= index < len(config.get(group, [])):
            raise ValueError
        del config[group][index]
    else:
        raise PermissionDenied
    if not any(
        config.get(k)
        for k in ("plans", "pools", "sections", "global", "new", "development", "custom")
    ):
        if action.startswith("remove"):
            return {}
        raise ValueError
    return checked(config)


@login_required
def builder(request, pk):
    m = authorize(request, pk, EDIT)
    c = m.contest
    t = words(request)
    sections = list(
        c.sources.exclude(section="")
        .values_list("section", flat=True)
        .order_by("section")
        .distinct()
    )
    work = Analysis.objects.filter(contest=c).first()
    config = current(c, work)
    form = Plan(
        request.POST if request.method == "POST" and request.POST.get("op") == "plan" else None,
        sections=sections,
        t=t,
    )
    if request.method == "POST":
        with transaction.atomic():
            c = Contest.objects.select_for_update().get(pk=pk)
            authorize(request, pk, EDIT)
            editable(request, c)
            if c.simulation_only or c.status != "draft":
                raise PermissionDenied
            if request.POST.get("revision") != str(c.config_version):
                messages.error(request, t["changed_config"])
                return redirect("builder", pk)
            try:
                if request.POST.get("op") == "adopt":
                    evidence = request.POST.get("authorization", "").strip()
                    if (
                        not request.POST.get("confirm")
                        or not criteria.label(evidence, 500)
                        or not work
                        or not work.preferences.get("blueprint")
                    ):
                        raise ValueError
                    version = c.policys.count() + 1
                    Policy.objects.create(
                        contest=c,
                        version=version,
                        config=checked(config),
                        actor=request.user,
                        effective=c.start if version == 1 else now(),
                        evidence=evidence,
                    )
                    c.synced = None
                    changed(c, request.user, "rules", version=version)
                    return redirect("desk", pk, "quality")
                edited = update(deepcopy(config), request, form, sections)
            except (ValueError, TypeError):
                messages.error(request, t["builder_error"])
            else:
                work, _ = Analysis.objects.select_for_update().get_or_create(contest=c)
                if edited:
                    work.preferences["blueprint"] = edited
                else:
                    work.preferences.pop("blueprint", None)
                work.save(update_fields=["preferences"])
                changed(c, request.user, "completion setup", operation=request.POST["op"])
                messages.success(request, t["draft_saved"])
                return redirect("builder", pk)
    can_edit = c.status == "draft" and not c.simulation_only and not (work and work.state in LIVE)
    score = [(k, t[k], config.get("scoring", {}).get(k, "")) for k in criteria.SCORE_KEYS]
    return render(
        request,
        "builder.html",
        {
            "section": "builder",
            "form": form,
            "c": c,
            "config": config,
            "work": work,
            "score_fields": score,
            "sections": sections,
            "edit": True,
            "can_edit": can_edit,
            "great": c.simulation_only,
            "caps": [
                (k, v)
                for k, v in config.items()
                if k in ("global", "new", "development", "custom") and v
            ]
            + list(config.get("sections", {}).items()),
        },
    )
