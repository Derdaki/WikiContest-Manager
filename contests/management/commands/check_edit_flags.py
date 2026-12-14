"""Cache only matched public edit flags for an immutable Great Contest cutoff."""

import json
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Max

from contests.bot_flags import cache_path, changes, fingerprint, match
from contests.models import Contest
from contests.wiki import Unavailable, Wiki


class Command(BaseCommand):
    help = "Private bot-flag evidence for pre-upgrade drafts. Never writes to the database."

    def add_arguments(self, p):
        p.add_argument("id", type=int)

    def handle(self, **opts):
        c = Contest.objects.get(pk=opts["id"])
        if not c.simulation_only or c.status != "draft" or not c.synced or c.policys.exists():
            raise CommandError("Requires a protected, unapproved historical snapshot")
        cutoff = c.articles.aggregate(last=Max("checked"))["last"] or c.synced
        points = {
            p["rid"]: (f["pageid"], p)
            for f in c.articles.values_list("facts", flat=True)
            for p in f.get("points", [])
            if "bot" not in p
        }
        if not points:
            raise CommandError("No legacy revisions")
        flags = {}
        try:
            for batch, q in enumerate(changes(Wiki(c.host), c.start, cutoff, rcnamespace=0), 1):
                for row in q["recentchanges"]:
                    pair = points.get(row.get("revid"))
                    if pair and match(row, *pair):
                        flags[fingerprint(c.host, *pair)] = row["bot"]
                if batch >= 300 or len(flags) == len(points):
                    break
        except Unavailable:
            raise CommandError("Edit flags unavailable, retry later") from None
        dest = cache_path(c)
        if not flags or dest.exists() and len(flags) < len(json.loads(dest.read_bytes())):
            raise CommandError("Insufficient evidence. Existing snapshot unchanged")
        with tempfile.NamedTemporaryFile(
            dir=settings.DATA, mode="w", encoding="utf-8", delete=False
        ) as out:
            json.dump(flags, out)
        Path(out.name).replace(dest)
        self.stdout.write(
            f"Verified public edit flags for {len(flags)} / {len(points)} revisions. No database changes."
        )
