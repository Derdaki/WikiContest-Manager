"""Isolate the per-user request budget alongside pytest's per-test databases."""

from uuid import uuid4

import pytest


@pytest.fixture(autouse=True)
def isolated_guard_cache(settings):
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": uuid4().hex,
        }
    }
