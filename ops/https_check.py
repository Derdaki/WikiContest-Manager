"""Anonymous HTTPS acceptance checks limited to the dedicated deployment."""

import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manager.oauth_registration import verified_redirect

ORIGIN = "https://wikicontest-manager.toolforge.org"


def verify(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    session = requests.Session()
    session.headers["User-Agent"] = "WikiContestManager/0.2 (dedicated deployment check)"
    for path in [
        "/",
        "/health/",
        "/info/guide/",
        "/demo/",
        "/demo/?mode=separate",
        "/analyze/",
        "/c/1/progress/",
        "/c/1/configuration/",
        "/info/privacy/",
        "/static/codex.css",
        "/static/site.css",
        "/static/site.js",
        "/contests/",
        "/c/1/overview/",
        "/api/v1/1/people/",
        "/export/1/reservation.csv",
        "/oauth/callback/",
        "/login/",
    ]:
        r = session.get(ORIGIN + path, timeout=20, allow_redirects=False)
        print(path, r.status_code)
        if path == "/login/":
            verify(r.status_code == 302, "OAuth sign-in unavailable")
            redirect = urlsplit(r.headers.get("Location", ""))
            verify(
                (redirect.scheme, redirect.netloc, redirect.path)
                == ("https", "meta.wikimedia.org", "/w/rest.php/oauth2/authorize"),
                "authorization endpoint",
            )
            query = parse_qs(redirect.query, keep_blank_values=True)
            verify(
                not redirect.fragment and verified_redirect(query),
                "OAuth consumer or callback mismatch",
            )
            verify(
                query.get("response_type") == ["code"]
                and query.get("redirect_uri") == [ORIGIN + "/oauth/callback/"]
                and query.get("code_challenge_method") == ["S256"]
                and all(
                    len(query.get(field, [])) == 1 and query[field][0]
                    for field in ("state", "code_challenge")
                )
                and not {"client_secret", "code_verifier", "access_token"}.intersection(query),
                "OAuth parameters",
            )
            verify(
                any(
                    c.name == "sessionid"
                    and c.secure
                    and c.has_nonstandard_attr("HttpOnly")
                    and c.get_nonstandard_attr("SameSite") == "Lax"
                    for c in session.cookies
                ),
                "OAuth cookie",
            )
            # Discard the test session without following the third-party redirect.
            try:
                denied = session.get(
                    ORIGIN + "/oauth/callback/",
                    params={"state": query["state"][0], "error": "access_denied"},
                    timeout=20,
                    allow_redirects=False,
                )
            except requests.RequestException:
                raise RuntimeError("Callback request failed") from None
            verify(denied.status_code == 400, "Authorization denial")
            protected = session.get(ORIGIN + "/contests/", timeout=20, allow_redirects=False)
            verify(
                protected.status_code == 302
                and protected.headers.get("Location", "").startswith("/login/"),
                "Private route after denial",
            )
        elif path.startswith(("/analyze/", "/contests/", "/c/", "/api/", "/export/")):
            loc = urlsplit(r.headers.get("Location", ""))
            verify(r.status_code == 302 and not loc.netloc and loc.path == "/login/", path)
        elif path == "/oauth/callback/":
            verify(r.status_code == 400, path)
        else:
            verify(r.status_code == 200 and r.content, path)
        if path.startswith("/demo/"):
            verify(
                r.text.count('class="evidence"') == (0 if "separate" in path else 2),
                "Demo scenario",
            )
        if path == "/health/":
            verify(r.json() == {"status": "ok"}, "database health")
        if path == "/":
            verify('dir="rtl"' in r.text, "Arabic landing")
            verify("frame-ancestors 'none'" in r.headers["Content-Security-Policy"], "CSP")
            verify("no-store" in r.headers["Cache-Control"], "cache")
            verify("max-age=" in r.headers["Strict-Transport-Security"], "HSTS")
            verify(r.headers["X-Frame-Options"] == "DENY", "frame protection")
            verify(r.headers["X-Content-Type-Options"] == "nosniff", "mime")
    print("HTTPS checks passed")


if __name__ == "__main__":
    main()
