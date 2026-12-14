import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_POST

from manager.oauth_registration import ready

from .models import Identity, Membership, Person
from .parsing import key, normalize
from .wiki import UA

BASE = "https://meta.wikimedia.org/w/rest.php/oauth2/"


class Guards:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") or request.method == "POST":
            ident = request.user.pk or request.META.get("REMOTE_ADDR", "unknown")
            rate = key(ident, int(time.time()) // 60)
            cache.add(rate, 0, timeout=70)
            if cache.incr(rate) > 90:
                return HttpResponse(status=429)
        response = self.get_response(request)
        response["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'"
        )
        response["Cache-Control"] = "private, no-store"
        return response


def begin(request):
    if not ready(settings):
        return render(request, "login.html", status=503)
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    request.session["oauth"] = [state, verifier, int(time.time())]
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    return redirect(
        BASE
        + "authorize?"
        + urlencode(
            {
                "response_type": "code",
                "client_id": settings.OAUTH_ID,
                "redirect_uri": settings.CALLBACK,
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
    )


@sensitive_variables()
def callback(request):
    saved = request.session.pop("oauth", None)
    code = request.GET.get("code", "")
    if (
        not saved
        or not code
        or len(code) > 4096
        or time.time() - saved[2] > 600
        or not secrets.compare_digest(saved[0].encode(), request.GET.get("state", "").encode())
    ):
        return HttpResponse(status=400)
    if not ready(settings):
        # Reject this obsolete flow and let session middleware persist state removal.
        return render(request, "login.html", status=400)
    try:
        token = requests.post(
            BASE + "access_token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": settings.OAUTH_ID,
                "client_secret": settings.OAUTH_SECRET,
                "redirect_uri": settings.CALLBACK,
                "code_verifier": saved[1],
            },
            headers={"User-Agent": UA},
            timeout=12,
            allow_redirects=False,
        )
        if token.status_code != 200:
            raise ValueError()
        profile = requests.get(
            BASE + "resource/profile",
            headers={"User-Agent": UA, "Authorization": "Bearer " + token.json()["access_token"]},
            timeout=12,
            allow_redirects=False,
        )
        if profile.status_code != 200:
            raise ValueError()
        obj = profile.json()
        sub = str(int(obj["sub"]))
        name = normalize(obj["username"])
        if not name or len(name) > 255 or int(sub) < 1:
            raise ValueError()
    except (ValueError, KeyError, TypeError, requests.RequestException):
        return HttpResponse(status=403)
    with transaction.atomic():
        user, created = User.objects.get_or_create(username="wm-" + sub)
        if created:
            user.set_unusable_password()
            user.save()
        identity, _ = Identity.objects.get_or_create(
            subject=sub, defaults={"name": name, "user": user}
        )
        if identity.name != name:
            identity.aliases = list(set(identity.aliases + [identity.name]))
            identity.name = name
            identity.save()
        if identity.user_id != user.pk or not user.is_active:
            raise PermissionDenied
    login(request, user)
    return redirect("/contests/")


@require_POST
def leave(request):
    logout(request)
    return redirect("/")


def names(user):
    if not hasattr(user, "wiki"):
        raise PermissionDenied
    return {normalize(x) for x in [user.wiki.name, *user.wiki.aliases]}


def authorize(request, pk, roles=("owner", "organizer", "reviewer", "viewer")):
    names(request.user)
    member = get_object_or_404(
        Membership.objects.select_related("contest"), contest_id=pk, user=request.user
    )
    if member.role not in roles:
        raise PermissionDenied
    return member


def independent(user, c, subject=None):
    known = names(user)
    if subject is not None:
        if not subject or normalize(subject) in known:
            raise PermissionDenied
    elif Person.objects.filter(contest=c, key__in=[key(n) for n in known]).exists():
        raise PermissionDenied
