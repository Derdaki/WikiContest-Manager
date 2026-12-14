"""Only read public Wikimedia metadata and wikitext. No arbitrary HTTP destinations."""

import re
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote, unquote, urlsplit

import requests

HOSTS = {
    lang + ".wikipedia.org"
    for lang in [
        "ar",
        "en",
        "fr",
        "es",
        "de",
        "it",
        "pt",
        "fa",
        "tr",
        "zh",
        "ja",
        "ary",
        "arz",
        "uk",
        "ru",
        "hi",
        "pl",
        "id",
        "nl",
        "sv",
        "bn",
        "sw",
        "ur",
    ]
}
UA = "WikiContestManager/0.2 (https://github.com/Derdaki/WikiContest-Manager; User:DERDAKI ILIAS)"


class Unavailable(Exception):
    pass


def address(url, host=None):
    u = urlsplit(url.strip())
    if (
        u.scheme != "https"
        or u.netloc not in HOSTS
        or host
        and host != u.netloc
        or not u.path.startswith("/wiki/")
    ):
        raise ValueError("Use a supported https://…wikipedia.org/wiki/… URL")
    title = unquote(u.path[6:]).replace("_", " ").strip()
    if not title or len(title) > 255 or re.search(r"[\x00-\x1f|#<>\[\]{}]", title):
        raise ValueError("Invalid page title")
    return u.netloc, title


def link(host, title):
    return f"https://{host}/wiki/" + quote(title.replace(" ", "_"), safe=":/")


def stamp(t):
    return datetime.fromisoformat(t).astimezone(UTC)


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def chunks(seq, n=12):
    group = []
    size = 0
    for title in seq:
        length = len(quote(title, safe="")) + 3
        if group and (len(group) >= n or size + length > 5800):
            yield group
            group = []
            size = 0
        group.append(title)
        size += length
    if group:
        yield group


class Wiki:
    def __init__(self, host):
        if host not in HOSTS:
            raise ValueError("Unsupported project")
        self.host = host
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})
        self.session.trust_env = False
        self.last = 0

    def get(self, **args):
        for attempt in range(4):
            delay = 2**attempt
            try:
                time.sleep(max(0, self.last + 0.3 - time.monotonic()))
                self.last = time.monotonic()
                with self.session.get(
                    "https://" + self.host + "/w/api.php",
                    params={
                        **args,
                        "format": "json",
                        "formatversion": 2,
                        "action": "query",
                        "maxlag": 5,
                    },
                    timeout=(8, 40),
                    allow_redirects=False,
                    stream=True,
                ) as r:
                    if r.status_code == 200:
                        buf = bytearray()
                        for part in r.iter_content(65536):
                            buf.extend(part)
                            if len(buf) > 16_000_000:
                                raise Unavailable("Oversized response")
                        import json

                        data = json.loads(buf)
                        if "query" in data:
                            return data
                        if data.get("error", {}).get("code") not in (
                            "maxlag",
                            "ratelimited",
                            "readonly",
                        ):
                            raise Unavailable("Invalid query response")
                    elif r.status_code not in (429, 502, 503, 504):
                        raise Unavailable("HTTP " + str(r.status_code))
                    retry = r.headers.get("Retry-After", "0")
                    try:
                        delay = max(delay, int(retry))
                    except ValueError:
                        delay = max(
                            delay,
                            (parsedate_to_datetime(retry) - datetime.now(UTC)).total_seconds(),
                        )
            except (requests.RequestException, ValueError):
                pass
            if delay > 120:
                exc = Unavailable("Retry later")
                exc.retry_after = delay
                raise exc
            if attempt < 3:
                time.sleep(delay)
        raise Unavailable("Retry budget exhausted")

    def pages(self, **args):
        token = {}
        for _ in range(3000):
            data = self.get(**args, **token)
            yield data["query"]
            if not data.get("continue"):
                return
            token = data["continue"]
        raise Unavailable("Continuation limit")

    def info(self, titles):
        for group in chunks(titles):
            result = self.get(titles="|".join(group), prop="info", redirects=1)["query"]
            aliases = {
                x["from"]: x["to"] for k in ("normalized", "redirects") for x in result.get(k, [])
            }
            pages = {x["title"]: x for x in result["pages"]}
            for title in group:
                key = title
                for _ in range(12):
                    if key not in aliases:
                        break
                    key = aliases[key]
                yield title, pages.get(key, {"title": key, "missing": True})

    def discover(self, roots, limit=300, depth=2):
        """Prefix enumeration is recursive. Follow only project and template namespaces."""
        found = {}
        visited = set()
        queue = list(dict.fromkeys(roots))
        clipped = False
        for title, p in self.info(queue):
            found[p["title"]] = p
            if p.get("ns", 0) <= 0:
                raise ValueError("Use project or template pages")
            prefix = p["title"].split(":", 1)[-1] + "/"
            for q in self.pages(
                list="allpages", apnamespace=p["ns"], apprefix=prefix, aplimit=min(500, limit)
            ):
                for x in q["allpages"]:
                    if len(found) >= limit:
                        clipped = True
                        break
                    found[x["title"]] = x
                if clipped:
                    break
        for _ in range(depth):
            batch = [x for x in queue if x not in visited][:36]
            if not batch or len(found) >= limit:
                break
            visited.update(batch)
            queue = []
            for group in chunks(batch):
                for q in self.pages(
                    titles="|".join(group),
                    prop="links|templates",
                    redirects=1,
                    plnamespace="4|10",
                    tlnamespace="4|10",
                    pllimit=500,
                    tllimit=500,
                ):
                    for p in q["pages"]:
                        for x in p.get("links", []) + p.get("templates", []):
                            title = x["title"]
                            related = any(r.split(":")[-1].split("/")[0] in title for r in roots)
                            if x["ns"] == 10 and not related:
                                continue
                            if len(found) >= limit:
                                clipped = True
                                break
                            found.setdefault(title, x)
                            if related and title not in visited and title not in queue:
                                queue.append(title)
        seen = set()
        result = []
        for original, p in self.info(list(found)[:limit]):
            key = p.get("pageid", p["title"])
            if key in seen:
                continue
            seen.add(key)
            result.append(p)
        return result, clipped or len(found) > limit

    def read(self, pageid, **args):
        for q in self.pages(
            pageids=pageid, prop="revisions", rvslots="main", rvprop="ids|timestamp|content", **args
        ):
            p = q["pages"][0]
            if p.get("missing") or p.get("invalid"):
                raise Unavailable("Page unavailable")
            yield from p.get("revisions", [])

    def revisions(self, pageid, start, end, last=None):
        # Inclusive API boundary. Resume at the last revision ID even for same-second edits.
        if not last:
            baseline = next(self.read(pageid, rvstart=iso(start), rvlimit=1, rvdir="older"), None)
            if baseline:
                yield baseline
        args = {"rvstartid": last} if last else {"rvstart": iso(start)}
        yield from self.read(pageid, rvdir="newer", rvend=iso(end), rvlimit=25, **args)
