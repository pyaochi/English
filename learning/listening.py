"""Audio practice with timestamped evidence and shared comprehension grading."""
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .models import ListeningTrack
from .models.curriculum import LEVELS
from .reading import grade, history, prepare, review


FORMATS = {"mc": "Multiple choice", "match": "Matching", "gap": "Fill in the blank",
           "note": "Note completion", "short": "Short answer"}
ACCENTS = ("American", "Northern English", "Scottish")


def clock(seconds):
    return f"{int(seconds)//60}:{int(seconds)%60:02}"


@require_safe
def center(request):
    tracks = ListeningTrack.objects.select_related("exam").order_by("exam__level_id", "pk")
    total = tracks.count()
    query = request.GET.get("q", "").strip()[:100]
    level = request.GET.get("level", "")
    accent = request.GET.get("accent", "")
    if level:
        tracks = tracks.filter(exam__level_id=level)
    if accent in ACCENTS:
        tracks = tracks.filter(accents__contains=accent)
    if query:
        tracks = tracks.filter(Q(exam__title__icontains=query) | Q(genre__icontains=query) |
                               Q(strategy__icontains=query))
    scores = {}
    for exam, _, score in history(request, "listening"):
        scores[exam] = max(scores.get(exam, 0), score)
    for track in tracks:
        track.best = scores.get(track.exam_id)
        track.duration = clock(track.seconds)
    return render(request, "listening/center.html", {
        "active": "listening", "title": "Listening", "tracks": tracks, "level": level,
        "levels": LEVELS, "accent": accent, "accents": ACCENTS, "query": query,
        "attempted": len(scores), "total": total,
    })


@require_http_methods(["GET", "POST"])
def player(request, slug, result_id=None):
    track = get_object_or_404(ListeningTrack.objects.select_related("exam"), slug=slug)
    items = list(track.exam.items.select_related("question").prefetch_related("question__answers"))
    if not items:
        raise Http404
    for cue in track.cues:
        cue["time"] = clock(cue["start"])
    for item in items:
        prepare(item, FORMATS)
        item.start = item.question.audio_url.partition("#t=")[2] or "0"
        item.time = clock(float(item.start))
    score = error = None
    if result_id is not None:
        score = review(request, track.exam, result_id, items, "listening")
    elif request.method == "POST":
        result_id = grade(request, track.exam, items, "listening")
        if result_id:
            return redirect("listening-review", slug=slug, result_id=result_id)
        error = "Give one valid answer for each question. Keep written answers under 151 characters."
    attempts = [(pk, score) for exam, pk, score in history(request, "listening") if exam == track.exam_id]
    return render(request, "listening/player.html", {
        "title": "Listening", "active": "listening", "track": track, "items": items,
        "attempts": attempts[:5], "score": score, "error": error,
    })
