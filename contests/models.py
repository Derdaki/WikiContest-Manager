from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models as m
from django.utils.timezone import now

from .wiki import link


class Identity(m.Model):
    user = m.OneToOneField(User, on_delete=m.CASCADE, related_name="wiki")
    subject = m.CharField(unique=True, max_length=100)
    name = m.CharField(max_length=255)
    aliases = m.JSONField(default=list)


class Contest(m.Model):
    name = m.CharField(max_length=150)
    description = m.TextField(blank=True)
    host = m.CharField(max_length=100)
    roots = m.JSONField(default=list)
    rules_title = m.CharField(max_length=255)
    language = m.CharField(max_length=3, default="ar")
    zone = m.CharField(max_length=64, default="UTC")
    start = m.DateTimeField()
    end = m.DateTimeField()
    status = m.CharField(max_length=20, default="draft", db_index=True)
    interval = m.PositiveIntegerField(default=5)
    cap = m.PositiveIntegerField(default=300)
    clipped = m.BooleanField(default=False)
    discovered = m.DateTimeField(null=True)
    synced = m.DateTimeField(null=True)
    lease = m.DateTimeField(null=True)
    token = m.CharField(max_length=64, blank=True)
    quality = m.JSONField(default=dict)
    appeals_enabled = m.BooleanField(default=False)
    config_version = m.PositiveIntegerField(default=1)

    @property
    def simulation_only(self):
        from .presets import protected

        return self.host == "ar.wikipedia.org" and any(
            protected(title) for title in [*self.roots, self.rules_title]
        )

    @property
    def home(self):
        return link(self.host, self.roots[0])

    @property
    def stale(self):
        return not self.synced or self.synced < min(now(), self.end) - timedelta(
            minutes=max(15, self.interval * 3)
        )

    @property
    def coverage(self):
        if not self.synced:
            return "insufficient"
        if self.stale:
            return "stale"
        return "partial" if self.clipped or self.quality.get("issues", True) else "sufficient"


class Owned(m.Model):
    contest = m.ForeignKey(Contest, on_delete=m.CASCADE, related_name="%(class)ss")

    class Meta:
        abstract = True


class Membership(Owned):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    role = m.CharField(max_length=16)

    class Meta:
        unique_together = ("contest", "user")


class Source(Owned):
    title = m.CharField(max_length=255)
    pageid = m.BigIntegerField(null=True)
    kind = m.CharField(max_length=20, default="pending")
    section = m.CharField(max_length=100, blank=True)
    parser = m.JSONField(default=dict)
    last = m.BigIntegerField(null=True)
    checked = m.DateTimeField(null=True)
    issue = m.CharField(max_length=160, blank=True)
    pending = m.JSONField(default=list)
    # stores a compact working state for restart, never raw page text
    snapshot = m.JSONField(default=list)

    class Meta:
        unique_together = (("contest", "pageid"), ("contest", "title"))

    @property
    def url(self):
        return link(self.contest.host, self.title)

    @property
    def indent(self):
        return "　" * min(self.title.count("/"), 8)

    @property
    def leaf(self):
        return self.title.split("/")[-1]


class Revision(m.Model):
    source = m.ForeignKey(Source, on_delete=m.CASCADE, related_name="history")
    rid = m.BigIntegerField()
    parent = m.BigIntegerField()
    at = m.DateTimeField(db_index=True)
    delta = m.JSONField()
    gap = m.CharField(max_length=90, blank=True)

    class Meta:
        unique_together = ("source", "rid")
        indexes = [  # noqa: RUF012
            m.Index(fields=["source", "at", "rid"])
        ]


class Policy(Owned):
    version = m.PositiveIntegerField()
    effective = m.DateTimeField()
    config = m.JSONField()
    evidence = m.CharField(max_length=600)
    actor = m.ForeignKey(User, on_delete=m.PROTECT, null=True)
    created = m.DateTimeField(default=now)

    class Meta:
        unique_together = ("contest", "version")
        ordering = ["effective", "version"]  # noqa: RUF012


class Person(Owned):
    key = m.CharField(max_length=64)
    name = m.CharField(max_length=255)
    account = m.BigIntegerField(null=True)
    registered = m.BooleanField(default=False)
    active = m.IntegerField(default=0)
    peak = m.IntegerField(default=0)
    episodes = m.IntegerField(default=0)
    counts = m.JSONField(default=dict)

    class Meta:
        unique_together = ("contest", "key")

    @property
    def profile(self):
        return link(self.contest.host, "User:" + self.name)

    @property
    def contributions(self):
        return link(self.contest.host, "Special:Contributions/" + self.name)


class Article(Owned):
    key = m.CharField(max_length=64)
    title = m.CharField(max_length=255)
    pageid = m.BigIntegerField(null=True)
    facts = m.JSONField(default=dict)
    checked = m.DateTimeField(null=True)

    class Meta:
        unique_together = ("contest", "key")


class Record(Owned):
    """Materialized reservations, timeline events, review cases and episodes."""

    category = m.CharField(max_length=20)
    key = m.CharField(max_length=64)
    participant = m.CharField(max_length=255, blank=True)
    article = m.CharField(max_length=255, blank=True)
    source_id_number = m.BigIntegerField(null=True)
    rid = m.BigIntegerField(null=True)
    at = m.DateTimeField()
    state = m.CharField(max_length=32)
    data = m.JSONField(default=dict)

    class Meta:
        unique_together = ("contest", "category", "key")
        indexes = [  # noqa: RUF012
            m.Index(fields=["contest", "category", "at"]),
            m.Index(fields=["contest", "participant"]),
        ]

    @property
    def evidence(self):
        return f"https://{self.contest.host}/w/index.php?oldid={self.rid}"

    @property
    def diff(self):
        return f"https://{self.contest.host}/w/index.php?diff={self.rid}&oldid=prev"


class Decision(Owned):
    key = m.CharField(max_length=64, db_index=True)
    participant = m.CharField(max_length=255)
    actor = m.ForeignKey(User, on_delete=m.PROTECT)
    action = m.CharField(max_length=30)
    reason = m.TextField()
    at = m.DateTimeField(default=now)
    evidence = m.JSONField(default=dict)

    class Meta:
        ordering = ["-id"]  # noqa: RUF012


class Audit(Owned):
    actor = m.ForeignKey(User, on_delete=m.PROTECT, null=True)
    at = m.DateTimeField(default=now)
    action = m.CharField(max_length=40)
    details = m.JSONField(default=dict)


class Notice(Owned):
    key = m.CharField(max_length=64)
    at = m.DateTimeField(default=now)
    kind = m.CharField(max_length=40)
    message = m.CharField(max_length=500)

    class Meta:
        unique_together = ("contest", "key")


class Run(Owned):
    started = m.DateTimeField(default=now)
    ended = m.DateTimeField(null=True)
    status = m.CharField(max_length=25, default="running")
    detail = m.CharField(max_length=160, blank=True)
    quality = m.JSONField(default=dict)


class Appeal(Owned):
    applicant = m.ForeignKey(User, on_delete=m.PROTECT, related_name="submitted")
    name = m.CharField(max_length=255)
    message = m.TextField()
    status = m.CharField(max_length=24, default="pending")
    reviewer = m.ForeignKey(User, on_delete=m.PROTECT, null=True, related_name="resolved")
    answer = m.TextField(blank=True)
    at = m.DateTimeField(default=now)
    updated = m.DateTimeField(auto_now=True)


class Analysis(m.Model):
    """One resumable web analysis per contest. A draft never changes status here."""

    contest = m.OneToOneField(Contest, on_delete=m.CASCADE, related_name="analysis")
    requested_by = m.ForeignKey(User, null=True, on_delete=m.SET_NULL)
    state = m.CharField(max_length=18, default="idle", db_index=True)
    phase = m.CharField(max_length=18, default="discover")
    target = m.DateTimeField(null=True)
    updated = m.DateTimeField(default=now)
    next_run = m.DateTimeField(null=True)
    request_id = m.CharField(max_length=32, blank=True)
    preferences = m.JSONField(default=dict)
    progress = m.JSONField(default=dict)
    detected = m.JSONField(default=dict)
    failures = m.JSONField(default=dict)
    suggestions = m.JSONField(default=list)
    problem = m.CharField(max_length=60, blank=True)
    run = m.ForeignKey(Run, null=True, on_delete=m.SET_NULL, related_name="work")


class SavedSetup(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    name = m.CharField(max_length=150)
    data = m.JSONField()
    created = m.DateTimeField(default=now)
