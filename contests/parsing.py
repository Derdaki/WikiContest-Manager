"""Adapters produce anonymous dictionaries so the same parser serves preview and replay."""

import hashlib
import json
import re
import unicodedata
from datetime import UTC, datetime
from functools import lru_cache

import mwparserfromhell as mw

from .wiki import iso


def key(*values):
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def normalize(x):
    s = unicodedata.normalize("NFC", re.sub("[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", str(x)))
    s = " ".join(s.replace("_", " ").split())
    return s[:1].upper() + s[1:]


def identity(name, account=None):
    return "id:" + str(account) if account else "name:" + normalize(name)


def number(s):
    return str(s).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))


def signed(s):
    s = number(s).replace("،", " ").lower()
    months = [
        "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر",
        "january february march april may june july august september october november december",
        "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    ]
    for row in months:
        for i, m in enumerate(row.split(), 1):
            s = s.replace(m, f"{i:02}")
    try:
        d = re.search(r"\b(\d{4})-(\d\d)-(\d\d)[t ](\d\d):(\d\d)", s)
        if d:
            return iso(datetime(*map(int, d.groups()), tzinfo=UTC))
        d = re.search(r"\b(\d{1,2}) +(\d{1,2}) +(\d{4})", s)
        h = re.search(r"(\d{1,2}):(\d{2})", s)
        if d and h:
            return iso(datetime(*map(int, (*reversed(d.groups()), *h.groups())), tzinfo=UTC))
    except ValueError:
        pass
    return ""


USER = re.compile(
    r"^(?:user(?: talk)?|utilisateur|discussion utilisateur|مستخدم|نقاش المستخدم|نقاش مستخدم|مستخدمة|special:contrib(?:ution)?s/|خاص:مساهمات/)(?::|(?<=/))",
    re.IGNORECASE,
)


def links(code):
    users = []
    titles = []
    for l in code.filter_wikilinks():
        t = normalize(str(l.title).lstrip(":").split("#")[0])
        if USER.match(t):
            users.append(normalize(USER.sub("", t)))
        elif not re.match(
            "^(?:file|ملف|تصنيف|category|ويكيبيديا|wikipedia|[a-z]{2,3}):", t, re.IGNORECASE
        ):
            titles.append(t)
    for t in code.filter_templates():
        if str(t.name).strip().lower() in ("مس", "u", "user", "مستخدم", "م", "user link") and t.has(
            1
        ):
            users.append(normalize(t.get(1).value))
    return list(dict.fromkeys(users)), titles


def field(s, user=False):
    c = mw.parse(str(s).strip())
    u, t = links(c)
    values = u if user else t
    if values:
        return values[0] if len(set(values)) == 1 else "??multi"
    return normalize(c.strip_code() if not c.filter_templates() else str(c))


MARKS = {
    "completed": "تم,نفذ,done,completed,fait",
    "cancelled": "ملغى,إلغاء,cancelled,canceled",
    "released": "released,تحرير",
    "expired": "منتهي,expired",
    "active": "ينفذ,active,reserved,محجوز",
}


def marked(raw, cfg):
    raw = str(raw).strip()
    if not raw:
        return cfg.get("blank", "active")
    if re.search(r"<(?:s|del|strike)>", raw, re.IGNORECASE):
        return "cancelled"
    tokens = {str(t.name).strip().lower() for t in mw.parse(raw).filter_templates()} | {raw.lower()}
    states = [
        k
        for k, v in MARKS.items()
        if tokens.intersection(x.lower().strip() for x in cfg.get(k, v).split(",") if x.strip())
    ]
    return states[0] if len(states) == 1 else "ambiguous"


def row(a, u, s, d, cfg, reg=False):
    a = field(a)
    u = field(u, True)
    if not u or re.fullmatch("[؟?ـ—-]+", u):
        if not reg and a and cfg.get("open_slots"):
            return None
        return {"issue": "missing participant", "article": a[:255]}
    if len(u) > 255 or re.search(r"[\[\]{}|<>?#؟/@]", u):
        problem = {"issue": "ambiguous participant", "article": a[:255]}
        if (
            not reg
            and cfg.get("open_slots")
            and cfg.get("min_bytes")
            and u.startswith("؟")
            and len(u) > 1
            and not d
            and not s
        ):
            candidate = row(a, u[1:], "", "", cfg) if "؟" not in u[1:] else None
            if candidate and candidate.get("state") == "pending" and not candidate.get("issue"):
                problem.update(raw_user=u, candidate=candidate["user"])
        return problem
    if reg:
        accepted = cfg.get("accepted", "")
        return {
            "user": u,
            "article": "",
            "state": "registered" if not accepted or str(s).strip() == accepted else "unverified",
        }
    if not a or len(a) > 255 or re.search(r"[\[\]{}|<>#]", a):
        return {"issue": "missing or invalid title", "user": u}
    status = marked(s, cfg)
    if status == "active" and cfg.get("min_bytes"):
        status = "pending"
    result = {"user": u, "article": a, "state": status, "signed": signed(d) if d else ""}
    if status == "ambiguous":
        result["issue"] = "unknown status"
    if d and not result["signed"]:
        result["issue"] = "unknown timestamp"
    return result


@lru_cache(maxsize=12000)
def template_rows(line, settings, reg):
    cfg = json.loads(settings)
    out = []
    for t in mw.parse(line).filter_templates():
        name = normalize(t.name).casefold()
        if name != normalize(cfg.get("template", "")).casefold():
            continue
        params = {str(p.name).strip(): str(p.value).strip() for p in t.params}
        if len(params) != len(t.params):
            out.append({"issue": "duplicate parameter"})
            continue

        def read(k, default, params=params):
            return params.get(cfg.get(k, default), "")

        out.append(
            row(
                read("article", "article"),
                read("user", "user"),
                read("status", "status"),
                read("date", "date"),
                cfg,
                reg,
            )
        )
    if not out and cfg.get("template") in line:
        out.append({"issue": "malformed template"})
    return out


def tables(text, cfg, reg):
    text = re.sub(r"\n[ ]+\|\|", " ||", text)
    tables = [t for t in mw.parse(text).filter_tags() if t.tag == "table"]
    for table in tables[cfg.get("table", 1) - 1 : cfg.get("table", 1)]:
        for tr in table.contents.filter_tags(matches=lambda x: x.tag == "tr"):
            cells = [
                str(t.contents).strip()
                for t in tr.contents.filter_tags(recursive=False)
                if t.tag == "td"
            ]
            if not cells:
                continue

            def read(k, default, cells=cells):
                i = int(cfg.get(k) or default)
                return cells[i - 1] if 0 < i <= len(cells) else ""

            if cfg.get("skip_example") and re.search(
                r"\(\s*(?:مثال|example|exemple)\s*\)\s*$", read("user", 2), re.IGNORECASE
            ):
                continue
            yield row(
                read("article", 1), read("user", 2), read("status", 0), read("date", 0), cfg, reg
            )


def lists(text, cfg, reg):
    for line in text.splitlines():
        if not line.lstrip().startswith(("*", "#", ":", ";")):
            continue
        c = mw.parse(line)
        u, a = links(c)
        if len(u) != 1 or not reg and len(a) != 1:
            yield {"issue": "unclear list item"}
            continue
        state = marked(line, cfg)
        if state == "ambiguous" and not any(
            str(t.name).strip().lower() not in ("مس", "u", "user") for t in c.filter_templates()
        ):
            state = "active"
        yield row(
            a[0] if a else "",
            u[0],
            "" if state == "active" else line,
            line if signed(line) else "",
            cfg,
            reg,
        )


def templates(text, cfg, reg):
    text = re.sub(r"(\{\{\s*[^|\n{}:]+:) +", r"\1", text)
    settings = json.dumps(cfg, sort_keys=True)
    lines = text.splitlines()
    name = cfg.get("template", "")
    if not name:
        raise ValueError("Missing template")
    # Isolated rows can be cached across thousands of revisions. Fall back for multiline templates.
    if any(name in line and line.count("{{") != line.count("}}") for line in lines):
        lines = [text]
    for line in lines:
        if name.casefold() in line.casefold():
            yield from template_rows(line, settings, reg)
        elif re.search(r"^\s*(?:[*#]|\{\{[^|]*?/صف\s*\|)", line) and (
            "[[" in line or "/صف" in line
        ):
            yield {"issue": "unmatched row"}


ADAPTERS = {"template": templates, "table": tables, "list": lists}


def extract(text, cfg, kind):
    if kind != "new" and cfg.get("min_bytes"):
        cfg = dict(cfg, min_bytes=0)
    if len(text) > 2500000:
        raise ValueError("Oversized page")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    out = []
    seen = {}
    matches = 0
    for i, record in enumerate(
        ADAPTERS[cfg.get("mode", "list")](text, cfg, kind == "registration"), 1
    ):
        matches += 1
        if i > 12000:
            raise ValueError("Too many rows")
        if record is None:
            continue
        r = dict(record)
        r["confidence"] = 0 if r.get("issue") else 1
        if r.get("issue"):
            r["row"] = i
        ident = (r.get("user"), r.get("article"))
        if ident in seen and r.get("user"):
            original = seen[ident]
            if kind == "registration" and not r.get("issue") and not original.get("issue"):
                if original["state"] == r["state"]:
                    original["repeated"] = original.get("repeated", 0) + 1
                    continue
                original.update(issue="conflicting registration", confidence=0, row=i)
                continue
            r.update(issue="duplicate representation", row=i, confidence=0)
        else:
            seen[ident] = r
        out.append(r)
    if not matches and text.strip():
        out.append({"issue": "unrecognized format", "confidence": 0})
    return out
