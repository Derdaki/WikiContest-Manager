"""Bounded public history slices. Only measurements and revision identifiers persist."""

import hashlib
import re
from datetime import timedelta

import mwparserfromhell as mw

from . import bot_flags
from .parsing import normalize
from .wiki import iso, stamp


def text_metrics(raw):
    if not isinstance(raw, str) or len(raw) > 750000:
        return {}
    code = mw.parse(raw)
    refs = set()
    kept = []
    definitions = set()
    uses = set()
    seen = 0
    valid = True
    for node in code.nodes:
        kind = str(node.tag).lower() if isinstance(node, mw.nodes.Tag) else ""
        if kind == "ref":
            seen += 1
            name = str(node.get("name").value).strip() if node.has("name") else ""
            content = " ".join(str(node.contents or "").split())
            if not content:
                uses.add(name)
                continue
            if name:
                if name in definitions:
                    valid = False
                definitions.add(name)
            # Reformatting a citation shouldn't create a new source.
            resource = re.search(
                r"\b10\.\d{4,9}/[^\s<>|}\]]+", content, re.IGNORECASE
            ) or re.search(r"https?://[^\s<>|}\]]+", content, re.IGNORECASE)
            if resource:
                refs.add(hashlib.sha256(resource[0].encode()).hexdigest())
        elif kind not in ("references", "gallery", "syntaxhighlight", "math", "nowiki", "table"):
            kept.append(node)
    valid &= uses <= definitions and seen == len(re.findall(r"<ref\b", raw, re.IGNORECASE))
    code = mw.wikicode.Wikicode(kept)
    plain = code.strip_code(normalize=True, collapse=True)
    result = {}
    if not re.search(r"[\u3400-\u9fff\u3040-\u30ff\u0e00-\u0e7f]|\{\{|\[\[", plain):
        result["words"] = len(
            re.findall(
                r"[^\W\d_]+(?:[’'-][^\W\d_]+)*", re.sub(r"[\u064b-\u065f]", "", plain), re.UNICODE
            )
        )
    if valid and len(refs) <= 500 and not re.search(r"\{\{\s*#tag\s*:\s*ref", raw, re.IGNORECASE):
        result["refs"] = sorted(refs)
    return result


def measure(raw, text):
    if not {"timestamp", "parentid", "size", "revid"} <= set(raw) or {
        "userhidden",
        "texthidden",
        "sha1hidden",
        "suppressed",
    }.intersection(raw):
        raise ValueError("Unavailable revision")
    p = {
        "rid": raw["revid"],
        "parent": raw["parentid"],
        "size": raw["size"],
        "at": raw["timestamp"],
        "actor": normalize(raw.get("user", "")) if raw.get("userid") else "",
        "actor_id": raw.get("userid", 0),
        "sha1": raw.get("sha1", ""),
        "revert": bool({"mw-rollback", "mw-undo", "mw-manual-revert"} & set(raw.get("tags", []))),
    }
    if text:
        body = raw.get("slots", {}).get("main", {}).get("content")
        if isinstance(body, str) and re.match(
            r"^\s*#(?:redirect|تحويل|redirection)\b", body, re.IGNORECASE
        ):
            p["redirect"] = True
        p.update(text_metrics(body))
    return p


def covers(f, need):
    return (
        f.get("advanced")
        and not f.get("building")
        and f.get("from") == iso(need["start"])
        and (not need["text"] or f.get("text"))
    )


def read(wiki, title, need, end, prior=None):
    """Get the strict predecessor and a single continued revision batch per pass."""
    start = need["start"].replace(microsecond=0)
    text = need["text"]
    result = {"advanced": True, "title": title, "points": [], "from": iso(start), "text": text}
    if not title or len(title) > 255 or re.search(r"[\x00-\x1f|#<>\[\]{}]", title):
        return dict(result, invalid=True, through=iso(end))
    fields = "ids|timestamp|user|userid|size|sha1|tags"
    common = {"titles": title, "prop": "revisions|info", "rvprop": fields}
    if text:
        common.update(rvprop=fields + "|content", rvslots="main")

    def read_page(**args):
        data = wiki.get(**common, **args)
        pages = data["query"].get("pages", [])
        if len(pages) != 1 or data.get("warnings"):
            raise ValueError("Unresolved title")
        page = pages[0]
        if page.get("ns") != 0 or "redirect" in page or "invalid" in page:
            raise ValueError("Unsupported page")
        return page, data.get("continue")

    try:
        cached = (
            prior
            and prior.get("advanced")
            and prior.get("from") == iso(start)
            and (not text or prior.get("text"))
            and not any(
                prior.get(k) for k in ("gap", "invalid", "uncertain", "missing", "redirect")
            )
        )
        if cached and prior.get("building") and prior.get("target") == iso(end):
            result = {**prior, "points": list(prior["points"])}
        else:
            before, _ = read_page(
                rvdir="older", rvstart=iso(start - timedelta(seconds=1)), rvlimit=1
            )
            if before.get("missing"):
                logs = wiki.get(
                    list="logevents",
                    letitle=title,
                    ledir="newer",
                    lestart=iso(start),
                    lelimit=1,
                    leprop="ids|type",
                )
                return dict(
                    result,
                    missing=True,
                    vacant=not logs.get("warnings") and logs["query"].get("logevents") == [],
                    through=iso(end),
                )
            result.update(pageid=before["pageid"], canonical=before["title"])
            if before.get("revisions"):
                result["baseline"] = measure(before["revisions"][0], text)
            logs = wiki.get(
                list="logevents",
                letitle=before["title"],
                ledir="newer",
                lestart=iso(start),
                lelimit=50,
                leprop="ids|type",
            )
            if (
                logs.get("warnings")
                or logs.get("continue")
                or any(
                    v.get("type") in ("move", "delete", "merge", "import") or "actionhidden" in v
                    for v in logs["query"].get("logevents", [])
                )
            ):
                return dict(result, uncertain=True, through=iso(end))
            if (
                cached
                and prior.get("pageid") == result["pageid"]
                and prior.get("baseline") == result.get("baseline")
                and not prior.get("building")
                and prior.get("through", "") <= iso(end)
            ):
                result["points"] = list(prior["points"])
        old = result["points"]
        args = {"rvstart": iso(start)}
        if result.get("cursor"):
            args = result.pop("cursor")
        elif old:
            args = {"rvstartid": old[-1]["rid"]}
        page, more = read_page(rvdir="newer", rvend=iso(end), rvlimit=10 if text else 100, **args)
        if page.get("pageid") != result["pageid"]:
            raise ValueError("Page changed")
        fresh = []
        prev = old[-1] if old else result.get("baseline")
        revisions = page.get("revisions", [])
        if "rvstartid" in args and (not revisions or revisions[0]["revid"] != args["rvstartid"]):
            raise ValueError("Invalid checkpoint")
        for raw in revisions:
            p = measure(raw, text)
            if prev and p["rid"] == prev["rid"]:
                if (p["size"], p["at"], p["sha1"]) != (prev["size"], prev["at"], prev["sha1"]):
                    raise ValueError("Changed history")
                continue
            if (
                p["parent"] != (prev["rid"] if prev else 0)
                or p["at"] < iso(start)
                or p["at"] > iso(end)
                or (prev and p["at"] < prev["at"])
            ):
                raise ValueError("Revision gap")
            fresh.append(p)
            prev = p
        if fresh:
            chunk = {**result, "points": fresh}
            bot_flags.lookup(wiki, chunk, stamp(fresh[0]["at"]), stamp(fresh[-1]["at"]))
            old.extend(fresh)
        if len(old) > 5000 or more and not fresh:
            raise ValueError("Unbounded history")
        if more:
            if "rvcontinue" not in more:
                raise ValueError("Missing cursor")
            result.update(
                cursor={"rvcontinue": more["rvcontinue"], "continue": more.get("continue", "-||")},
                building=True,
                target=iso(end),
                through=old[-1]["at"],
            )
        else:
            result.update(building=False, through=iso(end))
            if not old and not result.get("baseline"):
                result["uncertain"] = True
        return result
    except (KeyError, IndexError, TypeError, ValueError):
        return dict(result, points=[], gap=True, building=False, through=iso(end))
