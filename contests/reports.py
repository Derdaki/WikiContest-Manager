import csv
import io
import json

from django.core.paginator import Paginator
from django.db.models import OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, JsonResponse
from django.utils.timezone import now

from .models import Person
from .parsing import normalize
from .wiki import iso


def safe(value):
    s = str(value)
    return (
        "'" + s
        if s.lstrip(" \ufeff\t\n\r").startswith(("=", "+", "-", "@"))
        or s.startswith(("\r", "\n", "\t"))
        else s
    )


def select(c, section, params):
    q = params.get("q", "")[:120]
    if section == "people":
        rows = Person.objects.filter(contest=c, name__icontains=q)
        if params.get("min", "").isdecimal():
            rows = rows.filter(active__gte=int(params["min"][:5]))
        review = c.records.filter(category="episode", participant=OuterRef("name")).order_by(
            "-at", "-pk"
        )
        rows = rows.annotate(last_review=Coalesce(Subquery(review.values("state")[:1]), Value("")))
        if params.get("review"):
            rows = rows.filter(last_review=params["review"])
        order = params.get("sort", "-active")
        return rows.order_by(
            order if order in ["name", "-active", "-episodes", "-peak", "last_review"] else "name",
            "id",
        )
    if section not in ("reservation", "episode", "event", "issue"):
        raise Http404
    rows = c.records.filter(category=section).select_related("contest")
    if q:
        rows = rows.filter(Q(participant__icontains=q) | Q(article__icontains=q))
    if params.get("person"):
        rows = rows.filter(participant=normalize(params["person"]))
    if params.get("state"):
        rows = rows.filter(state=params["state"])
    if params.get("kind"):
        rows = rows.filter(data__kind=params["kind"])
    if params.get("source", "").isdecimal():
        rows = rows.filter(source_id_number=int(params["source"][:15]))
    from datetime import date

    for name, lookup in [("from", "at__date__gte"), ("to", "at__date__lte")]:
        if params.get(name):
            try:
                rows = rows.filter(**{lookup: date.fromisoformat(params[name])})
            except ValueError:
                raise Http404
    sort = params.get("sort")
    return rows.order_by(
        sort if sort in ("participant", "article", "at", "-at", "state") else "-at", "id"
    )


def report(request, c, section, fmt):
    meta = {
        "contest": c.name,
        "generated": iso(now()),
        "coverage": c.coverage,
        "configuration": c.config_version,
        "rules": list(c.policys.values("version", "effective", "config", "evidence")),
    }
    if section == "episode" and request.GET.get("scenario"):
        from .insights import filtered, scenarios, simulate

        mode = request.GET["scenario"]
        variants = scenarios(c, getattr(getattr(c, "analysis", None), "preferences", {}))
        if not c.synced or mode not in variants or fmt not in ("json", "csv", "xlsx"):
            raise Http404
        meta.update(
            private_simulation=True,
            scenario=mode,
            limits=variants[mode],
            as_of=iso(c.synced),
            review_required=True,
        )
        rows = filtered(request, simulate(c, variants[mode]))
    elif section == "quality":
        rows = [dict(c.quality, status=c.status, synced=c.synced)]
    elif section == "scores":
        from .workflow import rankings

        ranking = rankings(c)
        meta["provisional"] = True
        meta["scoring_enabled"] = ranking is not None
        rows = [{"participant": u, "points": n} for u, n in ranking or []]
    elif section == "config":
        rows = [
            {
                "host": c.host,
                "roots": c.roots,
                "rules": c.rules_title,
                "language": c.language,
                "zone": c.zone,
                "sources": list(
                    c.sources.exclude(kind__in=["support", "ignored", "pending"]).values(
                        "title", "kind", "section", "parser"
                    )
                ),
            }
        ]
    elif section == "decisions":
        rows = c.decisions.exclude(action="appealed").values(
            "at", "participant", "action", "key", "actor__wiki__name"
        )
    elif section == "people":
        rows = select(c, section, request.GET).values(
            "name", "active", "peak", "episodes", "registered", "counts"
        )
    else:
        rows = select(c, section, request.GET).values(
            "at", "state", "participant", "article", "rid", "source_id_number", "key", "data"
        )
    if fmt == "json":
        pg = Paginator(rows, 100).get_page(request.GET.get("page", 1))
        return JsonResponse(
            {
                "meta": meta,
                "total": pg.paginator.count,
                "page": pg.number,
                "pages": pg.paginator.num_pages,
                "rows": list(pg),
            },
            json_dumps_params={"ensure_ascii": False},
        )
    if fmt not in ("csv", "xlsx", "wiki"):
        raise Http404
    rows = list(rows[:10001])
    if len(rows) > 10000:
        return HttpResponse("Narrow filters to 10,000 records.", status=400)
    header = list(rows[0]) if rows else []

    def value(x):
        return safe(
            json.dumps(x, ensure_ascii=False, default=str)
            if isinstance(x, (dict, list))
            else x
            if x is not None
            else ""
        )

    matrix = (
        [[k, value(v)] for k, v in meta.items()]
        + [header]
        + [[value(r[k]) for k in header] for r in rows]
    )
    if fmt == "xlsx":
        from openpyxl import Workbook

        wb = Workbook(write_only=True)
        ws = wb.create_sheet("WikiContest")
        for row in matrix:
            ws.append(row)
        buf = io.BytesIO()
        wb.save(buf)
        response = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    elif fmt == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response.write("\ufeff")
        csv.writer(response).writerows(matrix)
    else:
        import html

        s = '{| class="wikitable"\n'
        for row in matrix:
            s += "|-\n" + "".join(
                "| <nowiki>" + html.escape(str(v)).replace("\n", " ") + "</nowiki>\n" for v in row
            )
        response = HttpResponse(s + "|}", content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="wikicontest-{c.pk}-{section}.{fmt}"'
    return response
