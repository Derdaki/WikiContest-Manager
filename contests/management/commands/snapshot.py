"""Generate a private, self-contained Arabic report with aggregate simulations."""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.template.loader import render_to_string
from django.utils.timezone import now

from contests.models import Contest, Person
from contests.sync import TRACKED, evaluate


class Command(BaseCommand):
    help = "Save an Arabic, aggregate-only comparison of the two Great Contest interpretations"

    def add_arguments(self, p):
        p.add_argument("id", type=int)
        p.add_argument("path")

    def handle(self, **o):
        c = Contest.objects.get(pk=o["id"])
        if not c.synced:
            raise CommandError("Run history first")
        comparisons = []
        for name, config in [
            ("٣ حجوزات مجتمعة", {"global": 3}),
            ("٣ جديدة ومهمّتان للتطوير", {"new": 3, "development": 2}),
        ]:
            x = evaluate(c, c.synced, [{"version": 0, "effective": c.start, "config": config}])
            eps = x["episodes"]
            comparisons.append(
                (name, len(eps), len({e["user"] for e in eps}), sum(1 for e in eps if not e["end"]))
            )
        src = c.sources.filter(kind__in=TRACKED).order_by("title")
        rows = [
            (
                s.leaf,
                s.last,
                s.history.count(),
                len([r for r in s.snapshot if not r.get("issue")]),
                s.kind,
            )
            for s in src
        ]
        content = render_to_string(
            "snapshot.html",
            {
                "c": c,
                "generated": now(),
                "comparisons": comparisons,
                "rows": rows,
                "reservations": c.records.filter(category="reservation").count(),
                "registered": Person.objects.filter(contest=c, registered=True).count(),
            },
        )
        with Path(o["path"]).open("x", encoding="utf-8") as f:
            f.write(content)
