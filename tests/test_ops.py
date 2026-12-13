import os
from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.core.management.base import CommandError
from django.utils.timezone import now

from contests.management.commands.archive_db import prune, rehearse


def test_archive_retention(tmp_path):
    expired = tmp_path / "wcm-20261001T000000000000Z.enc"
    current = tmp_path / "wcm-20261213T120000000000Z.enc"
    keep = tmp_path / "manual.enc"
    for path in (expired, current, keep):
        path.touch()
    for path in (expired, keep):
        ts = (now() - timedelta(days=9)).timestamp()
        os.utime(path, (ts, ts))
    prune(tmp_path, 7)
    assert current.exists() and keep.exists() and not expired.exists()


def test_corruption_refused(tmp_path):
    a = tmp_path / "archive.enc"
    a.write_bytes(b"damaged")
    with pytest.raises(CommandError):
        rehearse(a, Fernet(Fernet.generate_key()))


@pytest.mark.django_db
def test_prevent_restore_to_existing_database(tmp_path):
    from contests.management.commands.archive_db import capture

    cipher = Fernet(Fernet.generate_key())
    archive = tmp_path / "app.enc"
    archive.write_bytes(capture(cipher))
    with pytest.raises(CommandError, match="ToolsDB"):
        rehearse(archive, cipher, mariadb=True)
