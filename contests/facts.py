"""Obtain revision-specific size evidence. No article body is persisted."""

from .parsing import normalize
from .wiki import iso


def sizes(wiki, title, start, end):
    result = {"title": title, "points": []}
    for q in wiki.pages(
        titles=title,
        prop="revisions|info",
        rvdir="newer",
        rvstart=iso(start),
        rvend=iso(end),
        rvlimit=500,
        rvprop="ids|timestamp|user|userid|size",
    ):
        page = q["pages"][0]
        if page.get("missing") or page.get("invalid"):
            return dict(result, missing=True)
        if "redirect" in page:
            return dict(result, redirect=True)
        result.update(pageid=page["pageid"], canonical=page["title"])
        for r in page.get("revisions", []):
            if "size" not in r or "userhidden" in r or "texthidden" in r:
                result["gap"] = True
                continue
            result["points"].append(
                {
                    "at": r["timestamp"],
                    "rid": r["revid"],
                    "parent": r["parentid"],
                    "size": r["size"],
                    "actor": normalize(r["user"]) if r.get("userid") else "",
                }
            )
        if len(result["points"]) >= 5000:
            result["gap"] = True
            break
    return result
