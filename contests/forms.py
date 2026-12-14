from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms

from .engine import checked
from .parsing import MARKS
from .wiki import address

KINDS = [
    "pending",
    "new",
    "development",
    "registration",
    "rules",
    "submission",
    "scoring",
    "results",
    "support",
    "ignored",
    "custom",
]


class Setup(forms.Form):
    name = forms.CharField(max_length=150)
    description = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), max_length=1200
    )
    homepage = forms.CharField(max_length=1600)
    rules = forms.CharField(max_length=1600)
    extra = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), max_length=7000
    )
    language = forms.ChoiceField(choices=[("ar", "العربية"), ("en", "English"), ("fr", "Français")])
    start = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    zone = forms.CharField(initial="UTC", max_length=64)
    cap = forms.IntegerField(min_value=2, max_value=450, initial=250)
    interval = forms.IntegerField(min_value=5, max_value=1440, initial=5)

    def clean(self):
        d = super().clean()
        if self.errors:
            return d
        try:
            z = ZoneInfo(d["zone"])
            h, root = address(d.pop("homepage"))
            d["host"] = h
            d["roots"] = [root] + [
                address(x, h)[1] for x in d.pop("extra").splitlines() if x.strip()
            ]
            d["rules_title"] = address(d.pop("rules"), h)[1]
            if len(d["roots"]) > 10 or d["end"] < d["start"] or (d["end"] - d["start"]).days > 731:
                raise ValueError
            d["start"] = datetime.combine(d["start"], time.min, z)
            d["end"] = datetime.combine(d["end"] + timedelta(days=1), time.min, z)
        except (ZoneInfoNotFoundError, ValueError, OverflowError):
            raise forms.ValidationError("Check project, dates, time zone and URLs.")
        return d


BASIS = ("total", "nonbot", "participant")


class Parser(forms.Form):
    basis = forms.ChoiceField(choices=[(k, k) for k in BASIS], initial="total", required=False)
    mode = forms.ChoiceField(
        choices=[("template", "Template"), ("table", "Table"), ("list", "List")]
    )
    template = forms.CharField(max_length=255, required=False)
    table = forms.IntegerField(min_value=1, max_value=40, required=False, initial=1)
    section = forms.CharField(max_length=100, required=False)
    article = forms.CharField(required=False, max_length=90)
    user = forms.CharField(required=False, max_length=90)
    date = forms.CharField(required=False, max_length=90)
    status = forms.CharField(required=False, max_length=90)
    accepted = forms.CharField(required=False, max_length=90)
    min_bytes = forms.IntegerField(min_value=0, max_value=1000000, required=False)
    skip_example = forms.BooleanField(required=False)
    open_slots = forms.BooleanField(required=False)
    blank = forms.ChoiceField(
        choices=[("active", "Active"), ("ambiguous", "Review")], required=False
    )
    for item, value in MARKS.items():
        locals()[item] = forms.CharField(initial=value, max_length=220, required=False)

    def clean(self):
        d = super().clean()
        if self.errors:
            return d
        if d["mode"] == "template" and not d["template"]:
            raise forms.ValidationError("Template required")
        if d["mode"] == "table":
            for k in ["article", "user", "date", "status"]:
                if d.get(k) and (not d[k].isdecimal() or not 1 <= int(d[k]) <= 100):
                    raise forms.ValidationError("Use column numbers from 1 to 100.")
        return {k: v for k, v in d.items() if v not in ("", None)}


class Rules(forms.Form):
    combined = forms.IntegerField(min_value=0, max_value=1000, required=False)
    new = forms.IntegerField(min_value=0, max_value=1000, required=False)
    development = forms.IntegerField(min_value=0, max_value=1000, required=False)
    expires = forms.IntegerField(min_value=0, max_value=10000, required=False)
    expires_new = forms.IntegerField(min_value=0, max_value=10000, required=False)
    expires_development = forms.IntegerField(min_value=0, max_value=10000, required=False)
    release = forms.BooleanField(required=False)
    registration = forms.BooleanField(required=False)
    repeat = forms.IntegerField(min_value=0, max_value=1000, required=False)
    points_new = forms.IntegerField(min_value=0, max_value=10000, required=False)
    points_development = forms.IntegerField(min_value=0, max_value=10000, required=False)
    evidence = forms.CharField(required=False, max_length=500)
    confirm = forms.BooleanField(required=False)

    def __init__(self, *args, sections=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.sections = list(sections)
        for i, s in enumerate(self.sections):
            self.fields["s" + str(i)] = forms.IntegerField(
                label=s, min_value=1, max_value=1000, required=False
            )

    def config(self):
        d = self.cleaned_data
        return checked(
            {
                **{
                    k: d[k] or 0
                    for k in [
                        "new",
                        "development",
                        "expires",
                        "repeat",
                        "points_new",
                        "points_development",
                    ]
                },
                **{k: d[k] for k in ("expires_new", "expires_development") if d[k] is not None},
                "global": d["combined"] or 0,
                "release": d["release"],
                "registration": d["registration"],
                "sections": {
                    s: d["s" + str(i)] for i, s in enumerate(self.sections) if d["s" + str(i)]
                },
            }
        )
