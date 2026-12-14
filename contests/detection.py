"""Conservative classification of public sources. Never save raw page bodies."""

import re
from collections import Counter

import mwparserfromhell as mw

from . import presets
from .parsing import extract, normalize
from .sync import TRACKED

FIELDS = {
    "user": (
        "المستخدم",
        "مستخدم",
        "اسم المستخدم",
        "المشارك",
        "المحرر",
        "الحاجز",
        "المساهم",
        "اسم المشارك",
        "المتسابق",
        "اسم المتسابق",
        "username",
        "user",
        "editor",
        "participant",
        "utilisateur",
        "contributeur",
        "المستخدم الحاجز",
    ),
    "article": (
        "المقالة",
        "مقالة",
        "المقال",
        "اسم المقالة",
        "الموضوع",
        "عنوان المقالة",
        "عنوان المقال",
        "عنوان",
        "الصفحة",
        "المهمة",
        "article",
        "title",
        "page",
        "topic",
        "titre",
    ),
    "status": (
        "الحالة",
        "حالة",
        "الإنجاز",
        "التنفيذ",
        "نسبة الإنجاز",
        "حالة التنفيذ",
        "القبول",
        "status",
        "done",
        "état",
        "statut",
    ),
    "date": ("تاريخ الحجز", "التاريخ", "الوقت", "date", "timestamp", "time"),
}
REPORT = r"(?:^|/)(?:تقارير(?: المشاركين)?|مساهمات|تقرير|إنجازات|reports?|contributions?|soumissions)(?:/|$)"
TASK = r"حجز|حجوزات|مقالات جديدة|قائمة المقالات|مقالات مقترحة|المقالات المقترحة|reserv|booking|worklist|réserv|sign.?up"
DEV = r"تطوير|تحسين|توسيع|develop|expansion|improve|amélior|développement"
REG = r"المشاركون|المشاركين|تسجيل|المتسابقون|participants?|registr|sign.?up|inscriptions?"
RULE = r"شروط|قواعد|توجيهات|rules?|règlement|guidelines"
EXCLUDED = {"support", "ignored", "submission", "results", "scoring"}


def preliminary(c, title):
    t = title.casefold()
    if t.endswith((".css", ".js", ".json")):
        return "ignored", "stylesheet"
    if t.startswith(("template:", "قالب:", "modèle:", "module:", "وحدة:")):
        return "support", "template_page"
    if re.search(r"/(?:doc|documentation|شرح|توثيق|أرشيف|archive|sandbox|ملعب)(/|$)", t):
        return "support", "documentation"
    if re.search(REPORT, t) or re.search(
        r"/(?:participants?|المشاركون|المشاركين|المتسابقون)/[^/]+$", t
    ):
        return "submission", "individual"
    if re.search(r"/(?:نتائج|النتائج|الفائزون|results?|résultats|winners?)(?:/|$)", t):
        return "results", "results"
    if not c.simulation_only and not any(
        title == r or title.startswith(r + "/") for r in [*c.roots, c.rules_title]
    ):
        return "ignored", "unrelated"
    if c.simulation_only:
        k, _ = presets.arabic(title)
        if k != "pending":
            return k, "preset"
    if title == c.rules_title and title not in c.roots:
        return "rules", "rules"
    if re.search(RULE, t.split("/")[-1]):
        return "rules", "rules"
    return None, "inspect"


def field_map(columns):
    result = {}
    for key, header in columns:
        label = normalize(mw.parse(str(header)).strip_code()).casefold().strip(" :*")
        for field, words in FIELDS.items():
            if label in words and field not in result:
                result[field] = str(key).strip()
    return result


def infer(title, body):
    if not body.strip() or len(body) > 2500000:
        return "pending", {}, "uncertain"
    code = mw.parse(body)
    cues = (title + " " + " ".join(str(h.title) for h in code.filter_headings())[:700]).casefold()
    reg = bool(re.search(REG, cues))
    kind = "development" if re.search(DEV, cues) else "new"
    candidate = bool(re.search(TASK, cues) or kind == "development" or reg)
    adapters = []
    templates = Counter()
    for t in code.filter_templates()[:1200]:
        fields = field_map((str(p.name), p.name) for p in t.params)
        if "user" not in fields:
            continue
        if "article" not in fields and not reg:
            continue
        templates[(str(t.name).strip(), tuple(sorted(fields.items())))] += 1
    if templates:
        (name, fields), _ = templates.most_common(1)[0]
        if 0 < len(name) <= 255:
            adapters.append({"mode": "template", "template": name, **dict(fields)})
    for n, table in enumerate([t for t in code.filter_tags() if t.tag == "table"][:40], 1):
        head = [cell for cell in table.contents.filter_tags() if cell.tag == "th"]
        fields = field_map((i, str(h.contents).split("|")[-1]) for i, h in enumerate(head[:100], 1))
        if "user" in fields and ("article" in fields or reg):
            adapters.append({"mode": "table", "table": n, **fields})
    if candidate and re.search(r"(?m)^\s*[*#].*(?:\[\[|\{\{)", body):
        adapters.append({"mode": "list"})
    for cfg in adapters:
        task = "registration" if reg and "article" not in cfg else kind
        cfg.update(open_slots=True, blank="active")
        if task == "registration" and cfg["mode"] == "table":
            cfg["skip_example"] = True
        if task == "registration" and "status" in cfg:
            # Do not infer that a numeric or unfamiliar status is accepted.
            for value in ("مقبول", "accepted", "Accepted", "accepté"):
                if value in body:
                    cfg["accepted"] = value
                    break
            else:
                return "pending", cfg, "uncertain"
        if (
            task != "registration"
            and "status" not in cfg
            and cfg["mode"] != "list"
            and not candidate
        ):
            return "pending", cfg, "uncertain"
        try:
            rows = extract(body, cfg, task)
        except (ValueError, IndexError):
            continue
        if any(r.get("user") and not r.get("issue") for r in rows):
            if (
                task == "registration"
                and cfg.get("accepted")
                and not any(r.get("state") == "registered" for r in rows)
            ):
                return "pending", cfg, "uncertain"
            return task, cfg, "auto_" + cfg["mode"]
        if rows or candidate:
            return "pending", cfg, "uncertain"
    if candidate or re.search(r"\{\||\[\[(?:مستخدم|user|utilisateur):", body, re.IGNORECASE):
        return "pending", {}, "uncertain"
    if re.search(RULE, body[:2000], re.IGNORECASE):
        return "rules", {}, "rules"
    return "support", {}, "documentation"


def preview(body, cfg, kind):
    if kind not in TRACKED or not cfg:
        return {}
    rows = extract(body, cfg, kind)
    valid = [r for r in rows if not r.get("issue")]
    return {
        "matches": len(valid),
        "flags": len(rows) - len(valid),
        "examples": [
            {"article": r.get("article", ""), "state": r.get("state", "")} for r in valid[:2]
        ],
    }


def classify(c, s, body):
    k, why = preliminary(c, s.title)
    parser = {}
    if why == "preset":
        k, parser = presets.arabic(s.title)
    elif k is None:
        k, parser, why = infer(s.title, body)
    prefs = getattr(getattr(c, "analysis", None), "preferences", {})
    if k == "new" and not parser.get("min_bytes") and prefs.get("min_bytes"):
        parser = dict(parser, min_bytes=prefs["min_bytes"], basis=prefs.get("basis", "total"))
    return k, dict(parser), {"why": why, **preview(body, parser, k)}
