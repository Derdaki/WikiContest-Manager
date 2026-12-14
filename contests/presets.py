ROOT = "ويكيبيديا:مسابقة ويكيبيديا العربية الكبرى"
RULES = ROOT + "/المقالات المقترحة"
REG = ROOT + "/المشاركون"
NEW = {
    "mode": "template",
    "template": "تقدم تطوير مقالة مشروع ويكي/صف",
    "article": "المقالة",
    "user": "المستخدم",
    "open_slots": True,
    "min_bytes": 4000,
    "basis": "nonbot",
}
DEVELOPMENT = {
    "mode": "table",
    "article": "2",
    "user": "7",
    "status": "8",
    "blank": "ambiguous",
    "open_slots": True,
}
REGISTER = {
    "mode": "template",
    "template": "وب:مسابقة ويكيبيديا العربية الكبرى/مشارك",
    "user": "المستخدم",
    "status": "الحالة",
    "accepted": "مقبول",
}
LISTS = [
    RULES + "/" + s
    for s in [
        "تعليم",
        "سينما",
        "منوعة",
        "مقالات جديدة/تقانة",
        "مقالات جديدة/سياسة واقتصاد",
        "مقالات جديدة/طب",
        "مقالات جديدة/كرة قدم",
    ]
]
DEV = RULES + "/مهام تطوير خاصة/القائمة 1"


def protected(title):
    base = " ".join(title.replace("_", " ").split("/")[0].split()).lstrip(":")
    prefix, _, name = base.partition(":")
    return (
        prefix.casefold() in ("ويكيبيديا", "وب", "wikipedia", "project", "wp")
        and name.strip() == ROOT.split(":", 1)[1]
    )


def arabic(title):
    if title in LISTS:
        return "new", NEW
    if title == DEV:
        return "development", DEVELOPMENT
    if title == REG:
        return "registration", REGISTER
    if title in (ROOT, RULES):
        return "rules", {}
    if title.startswith(RULES + "/") and not title.endswith("/مقالات جديدة/القائمة 1"):
        return "pending", {}
    return "support", {}
