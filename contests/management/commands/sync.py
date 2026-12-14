import json

from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now

from contests.models import Contest
from contests.sync import Busy, run


class Command(BaseCommand):
    help = "Refresh due contests, or explicitly backfill a selected draft"

    def add_arguments(self, p):
        p.add_argument("--contest", type=int)
        p.add_argument("--articles", type=int, default=8)
        p.add_argument("--discover", action="store_true")

    def handle(self, *args, **o):
        cs = Contest.objects.all()
        if o["contest"]:
            cs = cs.filter(pk=o["contest"])
        else:
            from contests.analysis import drain

            drain()
            cs = cs.filter(status__in=["active", "queued"], start__lte=now()).exclude(
                status="active", analysis__isnull=False
            )
        failed = 0
        for c in cs:
            if c.simulation_only and not o["contest"]:
                continue
            if (
                not o["contest"]
                and c.status == "active"
                and c.synced
                and ((now() - c.synced).total_seconds() < c.interval * 60 or c.synced >= c.end)
            ):
                continue
            try:
                job = run(c, fact_budget=max(0, min(500, o["articles"])), refresh=o["discover"])
                self.stdout.write(
                    json.dumps({"contest": c.pk, "status": job.status, "quality": job.quality})
                )
                if c.status == "queued":
                    Contest.objects.filter(pk=c.pk, status="queued").update(status="draft")
            except Busy:
                self.stdout.write("Busy")
            except Exception as e:  # noqa: BLE001 - isolate failing contests and set exit status
                self.stderr.write(json.dumps({"contest": c.pk, "failure": type(e).__name__}))
                failed += 1
        if failed:
            raise CommandError(f"{failed} contest syncs failed")
