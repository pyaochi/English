"""Timed mock examinations. Each stage has a single server-owned clock."""
from datetime import timedelta
import json
from pathlib import Path
from uuid import UUID

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe, require_http_methods

from . import mock_ai
from .ielts import TRACKS
from .mock_scores import INTERVIEW, TABLE, WRITING, diagnose, evaluate, half, paper, speaking, writing
from .models import IELTSMock

DURATION = {"listening": 30, "reading": 60, "writing": 60, "speaking": 13}
MODES = {"full": "Full examination", **{k: k.title() for k in DURATION}}
TIMES = json.loads((Path(__file__).parent / "content/ielts_v1/mock_times.json").read_text())
RATINGS = [
    ("flow", "Fluency and Coherence", [
        "No response", "Isolated words", "Long pauses between words", "Frequent breakdowns",
        "Short turns with repetition", "Simple speech flows; longer turns need repair",
        "Sustained answers with some loss of coherence", "Extended, connected turns with occasional hesitation",
        "Fluent with rare language searches", "Fully coherent; pauses mainly for ideas"]),
    ("sound", "Pronunciation", [
        "No response", "Rarely intelligible", "Few recognisable words", "Often unintelligible",
        "Frequent effort for the listener", "Generally understandable with recurring strain",
        "Usually clear; inconsistent stress or sounds", "Clear with flexible stress and occasional lapses",
        "Easy to understand throughout; rare slips", "Effortless intelligibility and precise expressive control"]),
]


def owned(request):
    if request.user.is_authenticated:
        return IELTSMock.objects.filter(user=request.user)
    return IELTSMock.objects.filter(user=None, pk__in=request.session.get("mock_ids", []))


def claim(request, user):
    owned(request).update(user=user)


def base(track):
    if track not in TRACKS:
        raise Http404
    return dict(title="IELTS Mock Examination", active="ielts", track=track, track_name=TRACKS[track],
                tracks=TRACKS, modes=MODES, durations=DURATION)


@require_safe
def hub(request, track):
    ctx = base(track)
    runs = owned(request).filter(track=track).defer("answers", "results")
    mode = request.GET.get("mode")
    if mode in MODES:
        runs = runs.filter(mode=mode)
    ctx.update(page=Paginator(runs, 10).get_page(request.GET.get("page")), mode=mode)
    return render(request, "mock/hub.html", ctx)


@require_POST
def create(request, track, mode):
    if track not in TRACKS or mode not in MODES:
        raise Http404
    run = IELTSMock.objects.create(track=track, mode=mode, stage="listening" if mode == "full" else mode,
                                   user=request.user if request.user.is_authenticated else None)
    if not request.user.is_authenticated:
        request.session["mock_ids"] = request.session.get("mock_ids", []) + [run.pk]
    return redirect("mock-run", run.token)


def band(run):
    if run.completed and all(row["band"] is not None for row in run.results.values()):
        value = sum(row["band"] for row in run.results.values()) / len(run.results)
        return half(value)


def finish(run, now):
    skill = run.stage
    result = evaluate(run.track, skill, run.answers.get(skill, {}))
    result["expired"] = now >= run.deadline
    run.results[skill] = result
    if run.mode == "full" and len(run.results) < 4:
        run.stage = list(DURATION)[len(run.results)]
    else:
        run.completed = now
        run.overall = band(run)
        run.stage = "done"
    run.started = run.deadline = None
    run.save()


def turns():
    offset = 0
    rows = []
    for part, (title, length, prompts) in enumerate(INTERVIEW, 1):
        for i, text in enumerate(prompts):
            seconds = (30 if i else 180) if part == 2 else length // len(prompts)
            rows.append(dict(number=len(rows) + 1, title=title, part=part, start=offset,
                             prep=60 if part == 2 and not i else 0, prompt=text, duration=seconds))
            offset += seconds
    return rows


def layout(run, skill):
    answers = run.answers.get(skill, {})
    if skill == "speaking":
        return [dict(title="Interview", items=[dict(t, value=answers.get(str(t["number"]), "")) for t in turns()])]
    if skill == "writing":
        return [dict(title=f"Task {i}", items=[dict(number=i, prompt=p, value=answers.get(str(i), ""),
                     minimum=150 if i == 1 else 250, table=TABLE if i == 1 and run.track == "academic" else None)])
                for i, p in enumerate([WRITING[run.track], WRITING["essay"]], 1)]
    rows, number = [], 0
    for section in paper(run.track, skill):
        items = []
        for q in section["questions"]:
            number += 1
            items.append(dict(number=number, prompt=q["prompt"], kind=q["kind"], options=q["options"],
                              value=answers.get(str(number), "")))
        rows.append(dict(title=section["title"], passage=section.get("passage"), items=items))
    return rows


def store(run, data):
    skill = run.stage
    values = {}
    for section in layout(run, skill):
        for q in section["items"]:
            key = str(q["number"])
            value = data.get(key, "").strip()
            if len(value) > (100 if skill in ("reading", "listening") else 12000) or "\0" in value:
                return False
            if value and q.get("options") and value not in q["options"]:
                return False
            if value:
                values[key] = value
    run.answers[skill] = values
    return True


@require_http_methods(["GET", "POST"])
@transaction.atomic
def run_page(request, token):
    run = get_object_or_404(owned(request).select_for_update(), token=token)
    now = timezone.now()
    action = request.POST.get("action")
    if run.deadline and now >= run.deadline:
        finish(run, now)
        messages.info(request, "Time expired. Only the last saved answers were marked.")
    if action == "save" and (request.POST.get("stage") != run.stage or not run.started):
        return JsonResponse({"closed": True})
    if run.completed:
        return redirect("mock-report", token)
    skill = run.stage
    if request.method == "POST":
        if request.POST.get("stage") != skill:
            return redirect("mock-run", token)
        if action == "begin" and not run.started:
            run.started = now
            run.deadline = now + timedelta(minutes=DURATION[skill])
            run.save()
        elif action in ("save", "finish") and run.started:
            if not store(run, request.POST):
                return HttpResponseBadRequest("Invalid answer or answer length.")
            if action == "save":
                run.save(update_fields=["answers"])
                return JsonResponse({"saved": True})
            finish(run, now)
            if run.completed:
                return redirect("mock-report", token)
        return redirect("mock-run", token)
    ctx = base(run.track)
    ctx.update(run=run, stage=skill, minutes=DURATION[skill], test=MODES[run.mode])
    if run.started:
        ctx.update(sections=layout(run, skill), remaining=(run.deadline - now).total_seconds() * 1000,
                   times=[v["seconds"] for v in TIMES.values()])
    return render(request, "mock/run.html", ctx)


def update_result(run, skill, result):
    result["expired"] = run.results[skill]["expired"]
    run.results[skill] = diagnose(result)
    run.overall = band(run)
    run.save()


@require_POST
def assess(request, token, skill):
    run = get_object_or_404(owned(request), token=token, completed__isnull=False)
    if skill not in ("speaking", "writing") or skill not in run.results:
        raise Http404
    answers = run.answers.get(skill, {})
    if request.POST.get("action") == "rate" and skill == "speaking":
        with transaction.atomic():
            run = owned(request).select_for_update().get(pk=run.pk)
            if run.results[skill].get("pending"):
                for key, _, _ in RATINGS:
                    if request.POST.get(key) not in list("0123456789"):
                        return HttpResponseBadRequest("Choose both ratings.")
                    answers[key] = request.POST[key]
                run.answers[skill] = answers
                update_result(run, skill, speaking(answers))
        return redirect("mock-report", token)
    if not request.user.is_authenticated or request.POST.get("consent") != "yes":
        raise Http404
    if not cache.add(f"mock-ai:{request.user.pk}:{skill}", True, 45):
        messages.info(request, "Please wait 45 seconds between estimate requests.")
        return redirect("mock-report", token)
    result = None
    if skill == "writing" and settings.WRITING_AI_KEY:
        data = mock_ai.essays(run.track, answers)
        if data:
            result = writing(run.track, answers, data)
    elif skill == "speaking" and settings.SPEAKING_AI_KEY:
        audio = request.FILES.get("audio")
        if audio and 44 < audio.size <= 25000000:
            content = audio.read()
            if mock_ai.valid_wav(content):
                data = mock_ai.interview(content)
                if data:
                    result = speaking(answers, data)
    if result:
        with transaction.atomic():
            run = owned(request).select_for_update().get(pk=run.pk)
            update_result(run, skill, result)
    else:
        messages.info(request, "No valid estimate returned. Your current result is unchanged.")
    return redirect("mock-report", token)


@require_safe
def report(request, token):
    run = get_object_or_404(owned(request), token=token, completed__isnull=False)
    prior = owned(request).filter(track=run.track, mode=run.mode, completed__isnull=False,
                                  pk__lt=run.pk).defer("answers", "results")
    try:
        compare = UUID(request.GET.get("compare", ""))
    except ValueError:
        other = prior.first()
    else:
        other = prior.filter(token=compare).first()
    for key, row in run.results.items():
        if other:
            row["previous"] = other.results[key]["band"]
        if key in ("writing", "speaking"):
            row["sections"] = layout(run, key)
            row["ai"] = request.user.is_authenticated and bool(
                settings.WRITING_AI_KEY if key == "writing" else settings.SPEAKING_AI_KEY)
    ctx = base(run.track)
    ctx.update(run=run, prior=prior, other=other, ratings=RATINGS, test=MODES[run.mode])
    return render(request, "mock/report.html", ctx)
