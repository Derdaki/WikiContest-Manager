"""Independent binding for the dedicated Toolforge consumer. No credentials here."""

from hashlib import sha256
from hmac import compare_digest

HOST = "wikicontest-manager.toolforge.org"
CALLBACK = f"https://{HOST}/oauth/callback/"
# SHA-256 of the exact public OAuth 2 identifier verified on Meta (13 Dec 2026).
# Re-registering the consumer requires reviewing and updating this binding.
PUBLIC_ID_SHA256 = "97f7946d8d0b8b123abd07bb040a6df2f7e9275e20e843e091ea67c673cfc1b0"


def registered_client(value):
    return isinstance(value, str) and compare_digest(
        sha256(value.encode("utf-8")).hexdigest(), PUBLIC_ID_SHA256
    )


def ready(config):
    client, secret = config.OAUTH_ID, config.OAUTH_SECRET
    if not client or not secret or client == secret:
        return False
    if config.HOST == HOST:
        return (
            config.CALLBACK == CALLBACK
            and registered_client(client)
            and secret.isascii()
            and secret.isprintable()
            and not any(ch.isspace() for ch in secret)
        )
    return True


def verified_redirect(query):
    # Validate all occurrences, including a duplicate or a blank second client_id.
    values = query.get("client_id", [])
    return (
        len(values) == 1
        and registered_client(values[0])
        and query.get("redirect_uri") == [CALLBACK]
    )
