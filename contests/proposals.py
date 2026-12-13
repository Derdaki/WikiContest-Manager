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
    # A separate cap mentioned elsewhere in the document changes the scope.
    arabic_split = "منفصل" in text and "المهام" in text and "المقالات الجديدة" in text
    for line in text.splitlines():
        plain = mw.parse(line).strip_code().strip()
        for name, pat in PATTERNS.items():
            match = re.search(pat, number(plain), re.IGNORECASE)
            if match:
                if arabic_split and name in ("combined", "expires"):
                    name = "new" if name == "combined" else "expires_new"
                yield name, int(match[1]), plain[:420]
        if arabic_split:
            digits = number(plain)
            if "مهمتين" in plain and ("حجز" in plain or "المهام الخاصة" in plain):
                yield "development", 2, plain[:420]
            days = re.search(r"(\d{1,3})\s*أيام", digits)
            if days and "المهمة الخاصة" in plain:
                yield "expires_development", 24 * int(days[1]), plain[:420]
            thousands = re.search(r"(\d{1,3})\s*آلاف بايت", digits)
            if thousands:
                yield "min_bytes", 1000 * int(thousands[1]), plain[:420]


def suggest(c):
    s = c.sources.filter(title=c.rules_title).first()
    if not s or not s.pageid:
        return []
    rev = next(Wiki(c.host).read(s.pageid, rvlimit=1))
    return [
        (rule, value, quote, rev["revid"])
        for rule, value, quote in proposals(rev["slots"]["main"]["content"])
    ][:30]
