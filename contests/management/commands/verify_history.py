"""Check public revision metadata against the durable checkpoints. Never fetch restricted data."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from contests.models import Contest, Person
from contests.sync import TRACKED, notify
from contests.wiki import Wiki, iso


def inspect(c, w):
    failed = 0
    for s in c.sources.filter(kind__in=TRACKED):
        local = list(s.history.order_by("at", "rid").values_list("rid", flat=True))
        if not local:
            failed += 1
            continue
        seen = []
        hidden = False
        for data in w.pages(
            pageids=s.pageid,
            prop="revisions",
            rvstartid=local[0],
            rvend=iso(c.synced),
            rvdir="newer",
            rvlimit=500,
            rvprop="ids|timestamp|sha1",
        ):
            page = data["pages"][0]
            for rev in page.get("revisions", []):
                if "sha1hidden" in rev or "texthidden" in rev or "suppressed" in rev:
                    hidden = True
                seen.append(rev["revid"])
        if not hidden and seen == local:
            continue
        failed += 1
        with transaction.atomic():
            if hidden or not set(local).issubset(seen):
                s.history.all().delete()
                s.snapshot = []
                s.last = None
                s.checked = None
                c.records.all().delete()
                Person.objects.filter(contest=c).delete()
            s.issue = "Visibility or history changed"
            s.save()
            notify(c, "history", s.title, s.pageid)
    if failed:
        c.synced = None
        c.save(update_fields=["synced"])
    return failed


class Command(BaseCommand):
    help = "Compare revision metadata and purge inaccessible checkpoints"

    def add_arguments(self, p):
        p.add_argument("id", type=int)

    def handle(self, **o):
        from contests.sync import acquire

        c = Contest.objects.get(pk=o["id"])
        if not c.synced:
            raise CommandError("Run history first")
        token = acquire(c)
        try:
            failed = inspect(c, Wiki(c.host))
            if failed:
                raise CommandError(f"{failed} sources require reprocessing")
            self.stdout.write("Public revision ID sequences match stored checkpoints")
        finally:
            Contest.objects.filter(pk=c.pk, token=token).update(lease=None, token="")
