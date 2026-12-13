import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


def duplicate(source, target):
    if target.exists():
        raise CommandError("Use a fresh destination")
    if not source.is_file():
        raise CommandError("Source missing")
    with source.open("rb") as f:
        if f.read(16) != b"SQLite format 3\x00":
            raise CommandError("Invalid SQLite file")
    target.touch(mode=0o600, exist_ok=False)
    src = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise CommandError("Integrity failure")
        if dst.execute("PRAGMA foreign_key_check").fetchone():
            raise CommandError("Foreign key failure")
    finally:
        src.close()
        dst.close()


class Command(BaseCommand):
    help = "Online SQLite backup or verify a restore into a NEW file"

    def add_arguments(self, p):
        p.add_argument("destination")
        p.add_argument("--restore-from")

    def handle(self, **options):
        if connection.vendor != "sqlite":
            raise CommandError("Use mariadb-dump for ToolsDB")
        duplicate(
            Path(options["restore_from"] or connection.settings_dict["NAME"]).resolve(),
            Path(options["destination"]).resolve(),
        )
        self.stdout.write("Integrity and foreign keys OK")
