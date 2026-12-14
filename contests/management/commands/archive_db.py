"""Encrypted, consistent application backups and non-destructive restore rehearsals."""

import gzip
import io
import json
import os
import re
import secrets
import tempfile
from datetime import timedelta
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from django.apps import apps
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, connections, transaction
from django.utils.timezone import now

LABELS = ("auth.group", "auth.user", "contests")
PATTERN = re.compile(r"wcm-\d{8}T\d{12}Z\.enc")


def counts(alias):
    models = [apps.get_model(label) for label in LABELS[:2]]
    models.extend(apps.get_app_config("contests").get_models())
    return {m._meta.label_lower: m.objects.using(alias).count() for m in models}


def capture(cipher):
    """Keep reads on one snapshot, including tables written during the export."""
    stream = io.BytesIO()
    if connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
    with transaction.atomic(), gzip.open(stream, "wt", encoding="utf-8") as out:
        out.write(json.dumps(counts("default")) + "\n")
        call_command("dumpdata", *LABELS, natural_foreign=True, stdout=out, verbosity=0)
    return cipher.encrypt(stream.getvalue())


def rehearse(archive, cipher, mariadb=False, retain=False):
    """Load only into a new private DB. Only a new ToolsDB recovery may be kept."""
    try:
        data = cipher.decrypt(archive.read_bytes())
    except InvalidToken as exc:
        raise CommandError("Wrong backup key or damaged archive") from exc
    with tempfile.TemporaryDirectory() as folder:
        with gzip.open(io.BytesIO(data), "rb") as source:
            expected = json.loads(source.readline())
            fixture = Path(folder) / "content.json"
            fixture.write_bytes(source.read())
        alias = "wcm_rehearsal"
        if alias in connections.databases:
            raise CommandError("Rehearsal database alias already exists")
        config = {
            **connections.databases["default"],
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(Path(folder) / "drill.sqlite3"),
            "USER": "",
            "PASSWORD": "",
            "HOST": "",
            "PORT": "",
            "OPTIONS": {},
            "CONN_MAX_AGE": 0,
        }
        scratch = None
        if mariadb:
            default = connections.databases["default"]
            prefix = default["USER"]
            if (
                connection.vendor != "mysql"
                or not re.fullmatch(r"s[0-9]+", prefix)
                or default["NAME"] != prefix + "__wikicontest"
            ):
                raise CommandError("Use a dedicated ToolsDB runtime")
            scratch = prefix + "__wcmrestore" + secrets.token_hex(8)
            config = {**default, "NAME": scratch}
            # CREATE must succeed exclusively before cleanup can ever run.
            with connection.cursor() as cursor:
                cursor.execute(
                    f"CREATE DATABASE `{scratch}` CHARACTER SET utf8mb4 COLLATE utf8mb4_bin"
                )
        connections.databases[alias] = config
        verified = False
        try:
            call_command("migrate", database=alias, interactive=False, verbosity=0)
            if sum(expected.values()):
                call_command("loaddata", str(fixture), database=alias, verbosity=0)
            if mariadb:
                connections[alias].check_constraints()
            else:
                with connections[alias].cursor() as cursor:
                    cursor.execute("PRAGMA integrity_check")
                    if cursor.fetchone() != ("ok",):
                        raise CommandError("Integrity failure")
                    cursor.execute("PRAGMA foreign_key_check")
                    if cursor.fetchone():
                        raise CommandError("Foreign key failure")
            for label in ("contests.analysis", "contests.savedsetup"):
                expected.setdefault(label, 0)
            if expected != counts(alias):
                raise CommandError("Restore counts differ")
            verified = True
        finally:
            connections[alias].close()
            del connections[alias]
            del connections.databases[alias]
            if scratch and not (retain and verified):
                with connection.cursor() as cursor:
                    cursor.execute(f"DROP DATABASE `{scratch}`")
    if scratch and retain:
        return f"{sum(expected.values())} rows retained in {scratch}"
    return f"{sum(expected.values())} rows"


def prune(folder, days):
    before = (now() - timedelta(days=days)).timestamp()
    for path in folder.iterdir():
        if (
            PATTERN.fullmatch(path.name)
            and not path.is_symlink()
            and path.is_file()
            and path.stat().st_mtime < before
        ):
            path.unlink()


class Command(BaseCommand):
    help = "Encrypt and test a snapshot. --check replays an existing file in isolation."

    def add_arguments(self, p):
        p.add_argument("--directory", type=Path, default=Path.home() / "private" / "backups")
        p.add_argument("--check", type=Path)
        p.add_argument("--mariadb", action="store_true")
        p.add_argument("--retain-recovery", action="store_true")
        p.add_argument("--keep-days", type=int, default=7)

    def handle(self, **o):
        if (o["mariadb"] and not o["check"]) or (o["retain_recovery"] and not o["mariadb"]):
            raise CommandError("MariaDB restore requires --check ARCHIVE --mariadb")
        if o["keep_days"] < 1:
            raise CommandError("Retention must be positive")
        try:
            cipher = Fernet(os.environ["WCM_BACKUP_KEY"])
        except (KeyError, ValueError) as exc:
            raise CommandError("Provide a separate Fernet key in WCM_BACKUP_KEY") from exc
        dest = o["check"]
        if dest is None:
            folder = o["directory"]
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            if folder.is_symlink() or os.name == "posix" and folder.stat().st_mode & 0o077:
                raise CommandError("Private directory required")
            dest = folder / now().strftime("wcm-%Y%m%dT%H%M%S%fZ.enc")
            content = capture(cipher)
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
                tmp.write(content)
                tmp.flush()
                os.fsync(tmp.fileno())
            part = Path(tmp.name)
            try:
                total = rehearse(part, cipher)
                part.replace(dest)
            finally:
                part.unlink(missing_ok=True)
            prune(folder, o["keep_days"])
        else:
            total = rehearse(dest, cipher, o["mariadb"], o["retain_recovery"])
        engine = "MariaDB" if o["mariadb"] else "SQLite"
        self.stdout.write(f"{dest.name} verified in isolated {engine}, {total}")
