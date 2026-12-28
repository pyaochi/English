"""Vocabulary records, practice rounds and the UTC review schedule."""
from datetime import date, timedelta
from random import Random
from uuid import uuid4

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from .models import VocabularyEntry, WordAttempt, WordCollection, WordState
from .models.curriculum import LEVELS


MODES = {
    "cards": "Flashcards", "quiz": "Vocabulary quiz", "spelling": "Spelling test",
    "match": "Matching game", "challenge": "Word scramble", "daily": "Daily challenge",
    "review": "Spaced review",
}
LISTS = {"saved": "Notebook", "favorite": "Favorites", "difficult": "Difficult words", "due": "Due today"}
INTERVALS = (0, 1, 3, 7, 14, 30, 60)
FIELDS = ("saved", "favorite", "difficult", "note", "stage", "due", "reviewed",
          "attempts", "mistakes", "delayed_reviews", "lapses")


def context(**values):
    return {"active": "vocabulary", "title": "Vocabulary", **values}


def states(request):
    if request.user.is_authenticated:
        return {state.word_id: state for state in WordState.objects.filter(user=request.user)}
    result = {}
    for pk, raw in request.session.get("word_states", {}).items():
        state = WordState(word_id=int(pk), **raw)
        for attr in ("due", "reviewed"):
            if raw[attr]:
                setattr(state, attr, date.fromisoformat(raw[attr]))
        result[int(pk)] = state
    return result


def persist(request, state):
    if request.user.is_authenticated:
        state.user = request.user
        state.save()
    else:
        raw = {name: getattr(state, name) for name in FIELDS}
        for name in ("due", "reviewed"):
            if raw[name]:
                raw[name] = raw[name].isoformat()
        data = request.session.get("word_states", {})
        data[str(state.word_id)] = raw
        request.session["word_states"] = data


def import_words(request, user):
    saved = states(request)
    for pk in VocabularyEntry.objects.filter(pk__in=saved).values_list("pk", flat=True):
        saved[pk].user = user
        saved[pk].save()
    for attempt in request.session.get("word_attempts", []):
        WordAttempt.objects.create(user=user, **attempt)


def daily_score(request):
    today = timezone.localdate()
    if request.user.is_authenticated:
        return WordAttempt.objects.filter(user=request.user, mode="daily", date=today).first()
    return next((a for a in request.session.get("word_attempts", [])
                 if a["mode"] == "daily" and a["date"] == today.isoformat()), None)


def word_lists(saved):
    today = timezone.localdate()
    groups = {key: [pk for pk, s in saved.items() if getattr(s, key)]
              for key in ("saved", "favorite", "difficult")}
    groups["due"] = sorted((pk for pk, s in saved.items() if s.due and s.due <= today),
                           key=lambda pk: saved[pk].due)
    groups["recurring"] = [pk for pk, s in saved.items() if s.mistakes >= 2]
    return groups


def selection(request, groups):
    words = VocabularyEntry.objects.filter(collections__isnull=False).distinct().order_by("term")
    query = request.GET.get("q", "").strip()[:100]
    collection = request.GET.get("collection", "")
    subset = request.GET.get("list", "")
    if request.GET.get("level") in LEVELS:
        words = words.filter(level_id=request.GET["level"])
    if collection:
        words = words.filter(collections__slug=collection)
    if subset in groups:
        words = words.filter(pk__in=groups[subset])
    if query:
        words = words.filter(Q(term__icontains=query) | Q(definition__icontains=query) |
                             Q(synonyms__icontains=query) | Q(usage__icontains=query) |
                             Q(related_forms__icontains=query) | Q(collocations__icontains=query))
    return words


@require_safe
def center(request):
    saved = states(request)
    groups = word_lists(saved)
    delayed = sum(s.delayed_reviews for s in saved.values())
    lapses = sum(s.lapses for s in saved.values())
    words = Paginator(selection(request, groups), 12).get_page(request.GET.get("page"))
    for word in words:
        word.state = saved.get(word.pk)
    return render(request, "words/center.html", context(
        words=words, query=request.GET.get("q", "")[:100], subset=request.GET.get("list", ""),
        collection=request.GET.get("collection", ""),
        collections=WordCollection.objects.annotate(size=Count("entries")),
        shelves=[(k, label, len(groups[k])) for k, label in LISTS.items()] +
                [("recurring", "Missed twice or more", len(groups["recurring"]))],
        level=request.GET.get("level", ""), levels=LEVELS, delayed=delayed,
        remembered=delayed-lapses, retention=round(100*(delayed-lapses)/delayed) if delayed else None,
        due=len(groups["due"]), daily=daily_score(request),
        modes=[(k, v) for k, v in MODES.items() if k not in ("daily", "review")],
    ))


@require_http_methods(["GET", "POST"])
@transaction.atomic
def detail(request, pk):
    word = get_object_or_404(VocabularyEntry, pk=pk)
    state = states(request).get(pk, WordState(word=word))
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "note":
            note = request.POST.get("note", "").strip()
            if len(note) > 3000:
                return HttpResponseBadRequest("Notes may contain up to 3,000 characters.")
            state.note = note
            state.saved = bool(note) or state.saved
            messages.success(request, "Note saved." if note else "Note cleared.")
        elif action in ("saved", "favorite", "difficult"):
            setattr(state, action, not getattr(state, action))
            if action == "difficult" and state.difficult:
                state.stage = 0
                state.due = timezone.localdate()
        else:
            return HttpResponseBadRequest("Invalid notebook action.")
        if state.saved and not state.due:
            state.due = timezone.localdate()
        persist(request, state)
        return redirect("word", pk=word.pk)
    return render(request, "words/detail.html", context(word=word, state=state))


def schedule(state, correct, today):
    # Additional correct answers on the same day cannot inflate the interval.
    state.attempts += 1
    state.mistakes += int(not correct)
    if state.stage and state.reviewed and state.reviewed < today and state.due and state.due <= today:
        state.delayed_reviews += 1
        state.lapses += int(not correct)
    if not correct:
        state.stage = 0
        state.difficult = True
    elif state.reviewed != today or not state.stage:
        state.stage = min(state.stage + 1, len(INTERVALS) - 1)
        if state.stage >= 2:
            state.difficult = False
    state.reviewed = today
    state.due = today + timedelta(days=INTERVALS[state.stage])


def normalized(text):
    return " ".join(text.casefold().replace("’", "'").split())


def make_round(request, mode):
    today = timezone.localdate()
    token = str(uuid4())
    rng = Random(today.isoformat() if mode == "daily" else token)
    groups = word_lists(states(request))
    pool = list(VocabularyEntry.objects.filter(collections__isnull=False).order_by("pk")
                .values_list("pk", flat=True).distinct())
    if mode == "review":
        ids = [pk for pk in groups["due"] if pk in pool][:10]
    else:
        available = pool if mode == "daily" else list(selection(request, groups).values_list("pk", flat=True))
        ids = rng.sample(available, min(5, len(available)))
    if not ids or (mode == "match" and len(ids) < 2):
        messages.info(request, "Matching needs at least two words." if mode == "match"
                      else "No words are available for this round.")
        return redirect("words")
    options = {}
    for pk in ids:
        alternatives = [i for i in pool if i != pk]
        choices = [pk] + rng.sample(alternatives, min(3, len(alternatives)))
        rng.shuffle(choices)
        options[str(pk)] = choices
    rounds = request.session.get("word_rounds", {})
    rounds[token] = {"mode": mode, "ids": ids, "options": options, "day": today.isoformat(),
                     "filter": request.GET.urlencode()}
    request.session["word_rounds"] = dict(list(rounds.items())[-10:])
    return redirect("word-round", mode=mode, token=token)


def questions(run, token):
    ids = run["ids"]
    words = VocabularyEntry.objects.in_bulk({i for opts in run["options"].values() for i in opts})
    rng = Random(token)
    items = []
    for n, pk in enumerate(ids):
        if pk not in words:
            raise Http404
        word = words[pk]
        kind = ("quiz", "challenge", "spelling", "quiz", "challenge")[n] if run["mode"] == "daily" else run["mode"]
        letters = list(word.term)
        rng.shuffle(letters)
        if "".join(letters) == word.term:
            letters = letters[1:] + letters[:1]
        items.append({
            "word": word, "kind": kind, "name": f"q{n}", "letters": "".join(letters),
            "clue": word.example.replace(word.term, "____", 1),
            "options": [words[i] for i in run["options"][str(pk)] if i in words],
        })
    return items


def evaluate(items, answers):
    if items[0]["kind"] == "match" and len({answers.get(i["name"]) for i in items}) != len(items):
        return False
    for item in items:
        word, kind = item["word"], item["kind"]
        value = answers.get(item["name"], "")
        if not value.strip() or len(value) > 150:
            return False
        if kind in ("cards", "review"):
            if value not in ("again", "known"):
                return False
            item["correct"] = value == "known"
            item["response"] = "Remembered" if item["correct"] else "Review again"
        elif kind in ("quiz", "match"):
            options = item["options"] if kind == "quiz" else [i["word"] for i in items]
            selected = next((w for w in options if str(w.pk) == value), None)
            if not selected:
                return False
            item["correct"] = selected.pk == word.pk
            item["response"] = selected.term
        else:
            item["correct"] = normalized(value) == normalized(word.term)
            item["response"] = value
    return True


@require_safe
def start(request, mode):
    if mode not in MODES:
        raise Http404
    if mode == "daily" and daily_score(request):
        return redirect("words")
    return make_round(request, mode)


@require_http_methods(["GET", "POST"])
@transaction.atomic
def play(request, mode, token):
    token = str(token)
    rounds = request.session.get("word_rounds", {})
    run = rounds.get(token)
    if not run or run["mode"] != mode:
        messages.info(request, "This practice session has expired. Start a new round.")
        return redirect("words")
    items = questions(run, token)
    today = timezone.localdate()
    if "answers" not in run and mode == "daily" and (run["day"] != today.isoformat() or daily_score(request)):
        return redirect("words")
    error = None
    if request.method == "POST" and "answers" not in run:
        answers = {item["name"]: request.POST.get(item["name"], "") for item in items}
        if evaluate(items, answers):
            saved = states(request)
            record = {"token": token, "mode": mode, "date": today.isoformat(),
                      "total": len(items), "score": sum(i["correct"] for i in items)}
            if request.user.is_authenticated:
                if WordAttempt.objects.filter(token=token).exists():
                    return redirect("words")
                WordAttempt.objects.create(user=request.user, **record)
            else:
                request.session["word_attempts"] = request.session.get("word_attempts", []) + [record]
            for item in items:
                word = item["word"]
                state = saved.get(word.pk, WordState(word=word))
                schedule(state, item["correct"], today)
                persist(request, state)
            from .game import vocabulary_won
            vocabulary_won(request, record)
            run.update(answers=answers, score=record["score"])
            request.session["word_rounds"] = rounds
            return redirect("word-round", mode=mode, token=token)
        error = "Answer each question before finishing."
    if "answers" in run:
        evaluate(items, run["answers"])
    choices = [item["word"] for item in items]
    Random(token).shuffle(choices)
    return render(request, "words/play.html", context(
        run=run, items=items, choices=choices, mode=mode, name=MODES[mode], error=error,
    ))
