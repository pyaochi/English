"""Server-graded challenges, one-time rewards and retrieval practice."""
from datetime import date, timedelta
from string import ascii_uppercase

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import DailyActivity, LessonProgress, Profile, Question, Examination
from .progress import LESSON_XP, guest_history, summary


def state(request, lock=False):
    if not request.user.is_authenticated:
        return request.session.get("game", {})
    if lock:
        request.user.profile = Profile.objects.select_for_update().get(user=request.user)
    return request.user.profile.game


def save(request, game):
    if request.user.is_authenticated:
        profile = request.user.profile
        profile.game = game
        profile.save(update_fields=["game"])
    else:
        request.session["game"] = game
    if hasattr(request, "xp_before"):
        xp = summary(request)[1]
        if xp // 100 > request.xp_before // 100:
            messages.success(request, f"Level up! You reached experience level {xp // 100 + 1}.",
                             extra_tags="celebrate")
    if hasattr(request, "learning_stats"):
        del request.learning_stats


def bonus(game, day=None):
    return sum(r["xp"] for r in game.get("rewards", {}).values()
               if day is None or r["day"] == day.isoformat())


def hearts(game):
    return game["left"] if game.get("heart_day") == timezone.localdate().isoformat() else 5


def change_hearts(game, delta):
    if game.get("enabled"):
        game["left"] = min(5, max(0, hearts(game) + delta))
        game["heart_day"] = timezone.localdate().isoformat()


def award(request, game, key, title, points):
    rewards = game.setdefault("rewards", {})
    if key in rewards:
        return
    rewards[key] = {"day": timezone.localdate().isoformat(), "title": title, "xp": points}
    messages.success(request, title + (f" · +{points} XP" if points else ""), extra_tags="celebrate")


def daily_lessons(request):
    today = timezone.localdate()
    if request.user.is_authenticated:
        return LessonProgress.objects.filter(user=request.user, completed_at__date=today).count()
    return sum(t.date() == today for t in guest_history(request.session).values())


def active(request, game):
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    if request.user.is_authenticated:
        DailyActivity.objects.get_or_create(user=request.user, day=today)
        count = DailyActivity.objects.filter(user=request.user, day__range=(monday, today)).count()
    else:
        days = set(game.get("days", []))
        days.add(today.isoformat())
        game["days"] = sorted(days)
        count = sum(monday.isoformat() <= d <= today.isoformat() for d in days)
    if count >= 3:
        award(request, game, f"week:{monday}", "Three learning days this week!", 20)


def lesson_won(request, game):
    count = len(summary(request)[0])
    if daily_lessons(request) >= 2:
        award(request, game, f"daily:{timezone.localdate()}", "Two new lessons today!", 5)
    if count % 10 == 0 and count:
        award(request, game, f"milestone:{count}", f"{count} lessons mastered!", 15)
    active(request, game)


def miss(game, question, response, exam=None):
    game.setdefault("cards", {})[str(question.pk)] = {
        "due": timezone.localdate().isoformat(), "stage": 0, "response": response,
        "exam": exam.pk if exam else None,
    }


@transaction.atomic
def exam_feedback(request, exam, items, record, completed=False):
    game = state(request, lock=True)
    request.xp_before = summary(request)[1] - (LESSON_XP if completed else 0)
    for item, (_, choice, points) in zip(items, record["answers"], strict=True):
        if not points:
            answer = next((a.text for a in item.question.answers.all() if a.pk == choice), None)
            miss(game, item.question, answer or record.get("written", {}).get(str(item.pk), ""), exam)
    if completed:
        lesson_won(request, game)
    if record["score"] * 5 >= len(items) * 4 and (exam.kind != "placement" or record["cleared"]):
        if exam.checkpoint_id:
            award(request, game, f"unit:{exam.pk}", f"Unit complete! {exam.title}", 20)
        if len(items) >= 3 and record["score"] == len(items):
            award(request, game, f"perfect:{exam.pk}", f"Perfect score! {exam.title}", 5)
        key = f"pass:{exam.pk}"
        if key not in game.setdefault("passed", []):
            game["passed"].append(key)
            active(request, game)
    if record["cleared"]:
        level = record["cleared"]
        award(request, game, f"level:{level}", f"{level} cleared! Level trophy earned.", 0)
    save(request, game)


def vocabulary_won(request, record):
    if record["mode"] != "daily" or record["score"] < 4:
        return
    game = state(request, lock=True)
    request.xp_before = summary(request)[1]
    award(request, game, "words:" + record["date"], "Daily vocabulary challenge won!", 10)
    if record["score"] == record["total"]:
        award(request, game, "flawless:" + record["date"], "Perfect vocabulary round!", 5)
    active(request, game)
    save(request, game)


def due_cards(game):
    today = timezone.localdate().isoformat()
    return [key for key, card in game.get("cards", {}).items() if card["due"] <= today]


def challenges(request, game, dates):
    from .vocabulary import daily_score, states, word_lists
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    return {
        "daily_count": min(2, daily_lessons(request)),
        "weekly_count": min(3, sum(monday <= day <= today for day in dates)),
        "word_score": daily_score(request), "due_words": len(word_lists(states(request))["due"]),
        "due_count": len(due_cards(game)),
    }


@require_http_methods(["GET", "POST"])
@transaction.atomic
def hub(request):
    from .dashboard import activity
    game = state(request, lock=request.method == "POST")
    if request.method == "POST":
        game["enabled"] = request.POST.get("hearts") == "on"
        save(request, game)
        messages.success(request, "Heart preference saved.")
        return redirect("quests")
    today = timezone.localdate()
    dates = activity(request, today - timedelta(days=today.weekday()), today)[2]
    dates.update(date.fromisoformat(d) for d in game.get("days", []))
    future = [c["due"] for c in game.get("cards", {}).values() if c["due"] > today.isoformat()]
    return render(request, "quests.html", {
        "title": "Challenges", "active": "quests", "next_review": min(future, default=None),
        "rewards": reversed(list(game.get("rewards", {}).values())),
        **challenges(request, game, dates),
    })


@require_http_methods(["GET", "POST"])
@transaction.atomic
def review(request):
    from .pathway import prepare
    from .reading import normalize
    game = state(request, lock=request.method == "POST")
    due = due_cards(game)
    if not due:
        return redirect("quests")
    key = due[0]
    card = game["cards"][key]
    question = Question.objects.filter(pk=key).first()
    if not question:
        del game["cards"][key]
        save(request, game)
        return redirect("quests")
    prepare(question)
    typed = question.kind in ("gap", "text")
    exam = get_object_or_404(Examination, pk=card["exam"]) if card["exam"] else None
    if request.method == "POST":
        value = request.POST.get("answer", "").strip()
        if (request.POST.get("question") != key or len(request.POST.getlist("answer")) != 1
                or not value or len(value) > 150):
            return redirect("retry")
        correct = any(a.correct and (normalize(a.text) == normalize(value) if typed else str(a.pk) == value)
                      for a in question.options)
        if correct:
            request.xp_before = summary(request)[1]
            stage = card["stage"]
            if stage and f"recall:{key}:{stage}" not in game.get("rewards", {}):
                award(request, game, f"recall:{key}:{stage}", "Remembered after a break!", 3)
                active(request, game)
            change_hearts(game, 1)
            if stage == 3:
                del game["cards"][key]
                note = "Mastered!"
            else:
                interval = (1, 3, 7)[stage]
                card.update(stage=stage + 1, due=(timezone.localdate() + timedelta(days=interval)).isoformat())
                note = f"Next review in {interval} day{'s' if interval > 1 else ''}."
            messages.success(request, f"Correct! {note} {question.explanation}")
        else:
            card.update(stage=0, due=timezone.localdate().isoformat())
            messages.info(request, "Try again. " + question.explanation)
        save(request, game)
        return redirect("retry")
    return render(request, "retry.html", {
        "paragraphs": zip(ascii_uppercase, exam.reading_paper.passage.split("\n\n"))
        if hasattr(exam, "reading_paper") else (),
        "title": "Review", "active": "quests", "card": card, "question": question,
        "typed": typed, "exam": exam, "remaining": len(due),
    })
