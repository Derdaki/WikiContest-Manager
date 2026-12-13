from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from contests import presets
from contests.models import Contest, Identity, Membership
from contests.sync import discover
from contests.wiki import Wiki, stamp
from contests.workflow import audit


class Command(BaseCommand):
    help = "Import Arabic Great Contest into an isolated draft without activating any rules"

    def add_arguments(self, p):
        p.add_argument("--owner", required=True, help="Verified OAuth subject")

    def handle(self, **options):
        owner = Identity.objects.filter(subject=options["owner"]).first()
        if not owner:
            raise CommandError("Sign in with Wikimedia first")
        with transaction.atomic():
            c = Contest.objects.create(
                name="مسابقة ويكيبيديا العربية الكبرى 2026–2027",
                host="ar.wikipedia.org",
                roots=[presets.ROOT],
                rules_title=presets.RULES,
                start=stamp("2026-12-10T00:00:00Z"),
                end=stamp("2027-01-31T00:00:00Z"),
            )
            Membership.objects.create(contest=c, user=owner.user, role="owner")
            audit(c, owner.user, "preset")
        discover(c, Wiki(c.host))
        for s in c.sources.all():
            s.kind, s.parser = presets.arabic(s.title)
            s.section = s.leaf
            s.save()
        self.stdout.write(
            f"Created draft {c.pk}. Review all source classifications before monitoring."
        )
