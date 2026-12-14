"""Read-only candidate extraction. Phrases without a clear scope must be checked."""

import re

import mwparserfromhell as mw

from .parsing import number
from .wiki import Wiki

PATTERNS = {
    "expires": r"(\d{1,8})\s*(?:hours?|heures?|ساعة|ساعات)\b",
    "min_bytes": r"(\d{3,8})\s*(?:bytes?|octets?|بايت)",
    "combined": r"(?:حجز|reserve|réserver|maximum of|au maximum|up to)\s*(\d{1,8})\s*(?:مقالات|articles?)",
    "points_new": r"(\d{1,8})\s*(?:نقاط|points?)\s*(?:لكل|per|par)",
}


GROWTH = r"(?:add(?:ed|ing)?|expand|increase|growth|ajout\w*|augment\w*|enrichir|إضاف\w*|أضف|زيادة|تطوير)"
STEP = r"(\d{1,6})\s*(?:points?|نقاط|نقطة)\s*(?:per|par|لكل)\s*(\d{1,8})\s*(?:bytes?|octets?|بايت)"
QUALIFIERS = {
    "exclude_bots": r"(?:without|excluding|exclude|hors|sans|sauf|استبعاد|باستثناء|دون).{0,28}(?:bots?|robots?|بوتات)",
    "manual": r"manual (?:approval|confirmation|review)|validation manuelle|تأكيد يدوي|اعتماد يدوي",
    "marker": r"mark (?:as )?(?:done|complete)|marquer comme terminé|علامة (?:إنجاز|تم)|ضع (?:قالب )?تم",
}


def proposals(text):
    # A separate cap mentioned elsewhere in the document changes the scope.
    arabic_split = "منفصل" in text and "المهام" in text and "المقالات الجديدة" in text
    for line in text.splitlines():
        plain = mw.parse(line).strip_code().strip()
        digits = re.sub(r"(?<=\d)[,٬\u00a0\u202f ](?=\d{3}\b)", "", number(plain))
        step = re.search(STEP, digits, re.IGNORECASE)
        if step:
            yield "score_step", f"{int(step[1])} / {int(step[2])} B", plain[:420]
            digits = digits[: step.start()] + digits[step.end() :]
        for k, p in QUALIFIERS.items():
            if re.search(p, digits, re.IGNORECASE):
                yield k, 1, plain[:420]
        for m in re.finditer(
            r"(\d{1,8})\s*(?:additional\s+)?(words?|mots?|كلم(?:ة|ات)|references?|références?|مصادر|مراجع|%|٪)",
            digits,
            re.IGNORECASE,
        ):
            unit = m[2].lower()
            growth = re.search(
                GROWTH + r"|additional|supplémentaire|إضافي",
                digits[max(0, m.start() - 40) : m.end() + 16],
                re.IGNORECASE,
            )
            if unit in ("%", "٪"):
                if not growth:
                    continue
                k = "percent_growth"
            elif unit.startswith(("word", "mot", "كلم")):
                k = "added_words" if growth else "words"
            else:
                if not growth:
                    continue
                k = "references"
            yield k, int(m[1]), plain[:420]
        if not arabic_split:
            days = re.search(r"(\d{1,3})\s*(?:days?|jours?|أيام)\b", digits, re.IGNORECASE)
            if days:
                yield "expires", 24 * int(days[1]), plain[:420]
        for name, pat in PATTERNS.items():
            match = re.search(pat, digits, re.IGNORECASE)
            if match:
                if name == "min_bytes" and re.search(
                    GROWTH, digits[max(0, match.start() - 55) : match.start()], re.IGNORECASE
                ):
                    name = "added_bytes"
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
