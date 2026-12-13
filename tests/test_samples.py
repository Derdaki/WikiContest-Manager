from contests.parsing import extract
from contests.presets import NEW


def test_colon_not_namespace():
    s = "{{تقدم تطوير مقالة مشروع ويكي/صف|المقالة=فيلم: العنوان|المستخدم=س}}"
    assert extract(s, NEW, "new")[0]["article"] == "فيلم: العنوان"


def test_cedar():
    s = "{{ويكيبيديا:مسابقة الأرز/مشترك|مستخدم=اسم|حالة=1}}"
    cfg = {
        "mode": "template",
        "template": "ويكيبيديا:مسابقة الأرز/مشترك",
        "user": "مستخدم",
        "status": "حالة",
        "accepted": "1",
    }
    assert extract(s, cfg, "registration")[0]["state"] == "registered"


def test_environment():
    s = "{|\n|-\n|1\n| {{مس|اسم}}\n|[[مقالة]] [[أخرى]]\n|2\n|}"
    assert extract(s, {"mode": "table", "user": "2"}, "registration")[0]["user"] == "اسم"
