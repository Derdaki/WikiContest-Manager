"""Synthetic, equal-shaped values ensure a format check alone cannot pass."""

import hashlib
import secrets
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest

from manager import oauth_registration as reg

pytestmark = pytest.mark.django_db


@pytest.fixture
def consumer(settings, monkeypatch):
    settings.HOST = reg.HOST
    settings.CALLBACK = reg.CALLBACK
    settings.OAUTH_ID = secrets.token_hex(16)
    settings.OAUTH_SECRET = secrets.token_hex(16)
    digest = hashlib.sha256(settings.OAUTH_ID.encode()).hexdigest()
    monkeypatch.setattr(reg, "PUBLIC_ID_SHA256", digest)
    return settings


@pytest.mark.parametrize(
    "change", ["swap", "unrelated", "newline", "same", "empty", "wrong_callback", "secret_newline"]
)
def test_bad_consumer_has_no_public_redirect(consumer, client, change):
    if change == "swap":
        consumer.OAUTH_ID, consumer.OAUTH_SECRET = consumer.OAUTH_SECRET, consumer.OAUTH_ID
    elif change == "unrelated":
        consumer.OAUTH_ID = secrets.token_hex(16)
    elif change == "newline":
        consumer.OAUTH_ID += "\n"
    elif change == "same":
        consumer.OAUTH_SECRET = consumer.OAUTH_ID
    elif change == "empty":
        consumer.OAUTH_SECRET = ""
    elif change == "wrong_callback":
        consumer.CALLBACK = reg.CALLBACK.rstrip("/")
    else:
        consumer.OAUTH_SECRET += "\n"
    response = client.get("/login/", secure=True)
    assert response.status_code == 503
    assert "Location" not in response and "oauth" not in client.session
    assert not client.get("/", secure=True).context["login_ready"]


def test_correct_consumer_rotates_secret_without_changing_authorization_id(consumer, client):
    public = consumer.OAUTH_ID
    for _ in range(2):
        consumer.OAUTH_SECRET = secrets.token_hex(16)
        response = client.get("/login/", secure=True)
        assert response.status_code == 302
        destination = urlsplit(response.url)
        assert (destination.scheme, destination.netloc, destination.path) == (
            "https",
            "meta.wikimedia.org",
            "/w/rest.php/oauth2/authorize",
        )
        params = parse_qs(destination.query, keep_blank_values=True)
        assert params["client_id"] == [public] and params["redirect_uri"] == [reg.CALLBACK]
        assert reg.verified_redirect(params)
        assert "client_secret" not in params and "code_verifier" not in params
        for incorrect in (
            [consumer.OAUTH_SECRET],
            [public, ""],
            [public, public],
            [],
            [public + "\n"],
        ):
            assert not reg.verified_redirect(dict(params, client_id=incorrect))
        assert not reg.verified_redirect(dict(params, redirect_uri=[reg.CALLBACK.rstrip("/")]))


def test_configuration_change_blocks_pending_exchange(consumer, client):
    client.get("/login/", secure=True)
    state = client.session["oauth"][0]
    consumer.OAUTH_ID, consumer.OAUTH_SECRET = consumer.OAUTH_SECRET, consumer.OAUTH_ID
    with patch("contests.access.requests.post") as exchange:
        response = client.get("/oauth/callback/", {"code": "fixture", "state": state}, secure=True)
    assert response.status_code == 400
    exchange.assert_not_called()
    assert "oauth" not in client.session
