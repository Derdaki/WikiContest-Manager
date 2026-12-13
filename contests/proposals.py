"""Read-only candidate extraction. Phrases without a clear scope must be checked."""

import re

import mwparserfromhell as mw

from .parsing import number
from .wiki import Wiki

PATTERNS = {
    "expires": r"(\d+)\s*(?:hours?|heures?|ساعة|ساعات)\b",
    "min_bytes": r"(\d{4,})\s*(?:bytes?|octets?|بايت)",
    "combined": r"(?:حجز|reserve|réserver|maximum of)\s*(\d+)\s*(?:مقالات|articles?)",
    "points_new": r"(\d+)\s*(?:نقاط|points?)\s*(?:لكل|per|par)",
}


def proposals(text):
    for line in text.splitlines():
        plain = mw.parse(line).strip_code().strip()
        for name, pat in PATTERNS.items():
            match = re.search(pat, number(plain), re.IGNORECASE)
            if match:
                yield name, int(match[1]), plain[:420]


def suggest(c):
    s = c.sources.filter(title=c.rules_title).first()
    if not s or not s.pageid:
        return []
    rev = next(Wiki(c.host).read(s.pageid, rvlimit=1))
    return [
        (rule, value, quote, rev["revid"])
        for rule, value, quote in proposals(rev["slots"]["main"]["content"])
    ][:30]
