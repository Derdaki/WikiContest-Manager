"""Anonymous HTTPS acceptance checks limited to the dedicated deployment."""

from urllib.parse import urlsplit

import requests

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
            verify(
                r.status_code == 503
                or (
                    r.status_code == 302
                    and r.headers["Location"].startswith(
                        "https://meta.wikimedia.org/w/rest.php/oauth2/authorize?"
                    )
                ),
                path,
            )
        elif path.startswith(("/contests/", "/c/", "/api/", "/export/")):
            loc = urlsplit(r.headers.get("Location", ""))
            verify(r.status_code == 302 and not loc.netloc and loc.path == "/login/", path)
        elif path == "/oauth/callback/":
            verify(r.status_code == 400, path)
        else:
            verify(r.status_code == 200 and r.content, path)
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
