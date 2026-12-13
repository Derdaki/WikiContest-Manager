"""One-time, maintainer-only handoff of an imported, unowned draft."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from contests.models import Contest, Identity, Membership
from contests.workflow import audit


class Command(BaseCommand):
    help = "Bind an unowned draft to an explicitly verified OAuth subject and name"

    def add_arguments(self, p):
        p.add_argument("id", type=int)
        p.add_argument("--subject", required=True)
        p.add_argument("--name", required=True)

    @transaction.atomic
    def handle(self, **opts):
        c = Contest.objects.select_for_update().get(pk=opts["id"])
        if c.status != "draft" or c.memberships.exists() or c.policys.exists() or c.lease:
            raise CommandError("Requires an idle, unowned draft with no policy")
        person = (
            Identity.objects.select_for_update()
            .filter(subject=opts["subject"], user__is_active=True)
            .first()
        )
        if (
            not person
            or person.name != opts["name"]
            or person.user.username != "wm-" + person.subject
        ):
            raise CommandError("Sign in first and verify the Wikimedia account and subject")
        Membership.objects.create(contest=c, user=person.user, role="owner")
        audit(c, None, "maintainer handoff", subject=person.subject)
        self.stdout.write("Draft owner assigned. No policy or monitoring enabled.")
