"""Private correction requests, separate from public evidence and review findings."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .access import independent, names
from .models import Appeal, Contest, Membership
from .sync import notify
from .workflow import audit


@login_required
def appeals(request, pk):
    c = get_object_or_404(Contest, pk=pk)
    member = Membership.objects.filter(
        contest=c, user=request.user, role__in=["reviewer", "organizer", "owner"]
    ).exists()
    account = names(request.user)
    if not c.appeals_enabled and not member:
        raise PermissionDenied
    if request.method == "POST":
        text = request.POST.get("message", "").strip()
        if not 1 <= len(text) <= 1500:
            raise PermissionDenied
        with transaction.atomic():
            if "case" in request.POST:
                if not member:
                    raise PermissionDenied
                case = get_object_or_404(
                    Appeal.objects.select_for_update(),
                    contest=c,
                    pk=request.POST["case"],
                    status="pending",
                )
                if case.applicant_id == request.user.pk:
                    raise PermissionDenied
                independent(request.user, c, case.name)
                case.status = request.POST.get("result")
                if case.status not in ("resolved", "dismissed", "information"):
                    raise PermissionDenied
                case.answer = text
                case.reviewer = request.user
                case.save()
            else:
                if not c.appeals_enabled or request.user.wiki.name not in account:
                    raise PermissionDenied
                if c.appeals.filter(applicant=request.user, status="pending").count() >= 5:
                    raise PermissionDenied
                case = Appeal.objects.create(
                    contest=c, applicant=request.user, name=request.user.wiki.name, message=text
                )
                notify(c, "appealed", str(case.pk), case.pk)
            audit(c, request.user, "appeal", case=case.pk, status=case.status)
        return redirect("appeals", pk)
    cases = c.appeals.all() if member else c.appeals.filter(applicant=request.user)
    return render(
        request,
        "appeals.html",
        {"contest": c, "cases": cases.order_by("-pk")[:100], "can_review": member},
    )
