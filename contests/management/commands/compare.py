import json

from django.core.management.base import BaseCommand, CommandError

from contests.models import Contest
from contests.sync import evaluate


class Command(BaseCommand):
    help = "Aggregate-only counterfactuals. Never changes production records."

    def add_arguments(self, p):
        p.add_argument("id", type=int)

    def handle(self, **o):
        c = Contest.objects.get(pk=o["id"])
        if not c.synced:
            raise CommandError("Run history first")
        out = {
            "until": c.synced.isoformat(),
            "quality": c.quality,
            "coverage": c.coverage,
            "simulation_only": True,
        }
        sets = []
        for label, cfg in [("combined", {"global": 3}), ("separate", {"new": 3, "development": 2})]:
            result = evaluate(c, c.synced, [{"version": 0, "effective": c.start, "config": cfg}])
            episodes = result["episodes"]
            users = {e["user"] for e in episodes}
            sets.append(users)
            out[label] = {
                "episodes": len(episodes),
                "participants": len(users),
                "open": sum(e["end"] is None for e in episodes),
            }
        out["only_combined"] = len(sets[0] - sets[1])
        out["only_separate"] = len(sets[1] - sets[0])
        self.stdout.write(json.dumps(out, indent=2))
