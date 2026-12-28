"""Ordered curriculum, access decisions and assessment scoring."""
from collections import Counter
from datetime import datetime
from itertools import groupby
from random import shuffle

from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .catalog import BY_KEY
from .models import CEFRLevel, Examination, ExamAttempt, ExamResponse, ExamResult, Lesson
from .models.curriculum import LEVELS


def published():
    return Lesson.objects.filter(published=True, guide__isnull=True).exclude(
        key__startswith="plus-").select_related("unit__module__course__level").order_by(
        "unit__module__course__level_id", "unit__module__course__position",
        "unit__module__position", "unit__position", "position",
    )


def credits(request):
    if request.user.is_authenticated:
        history = ExamResult.objects.filter(
            attempt__user=request.user, attempt__exam__path_key__isnull=False
        ).values_list("attempt__exam__path_key", "score", "maximum", "cleared_level_id")
    else:
        history = [(r["key"], r["score"], len(r["answers"]), r["cleared"])
                   for r in request.session.get("assessments", []) if r["key"]]
    passed, cleared = set(), ""
    for key, score, total, level in history:
        if score * 5 >= total * 4:
            passed.add(key)
        cleared = max(cleared, level or "")
    return passed, cleared


def roadmap(request, done):
    if hasattr(request, "roadmap"):
        return request.roadmap
    passed, cleared = credits(request)
    levels = {level.code: level for level in CEFRLevel.objects.all()}
    for level in levels.values():
        level.units = []
        level.total = level.completed = 0
        level.mastered = level.code <= cleared
        level.exam_key = level.code.lower()
    lessons = published().select_related("unit__checkpoint_exam").defer("concept", "example", "task")
    locked, by_key, checkpoints = set(), {}, {}
    upcoming = next_exam = None
    for _, group in groupby(lessons, key=lambda lesson: lesson.unit_id):
        items = list(group)
        unit = items[0].unit
        course = unit.module.course
        level = levels[course.level_id]
        exam = getattr(unit, "checkpoint_exam", None)
        unit.exam = exam
        unit.number = len(level.units) + 1
        unit.nodes = items
        unit.completed = sum(l.key in done for l in items)
        unit.passed = bool(exam and exam.path_key in passed)
        unit.skipped = level.mastered and not unit.passed
        level.units.append(unit)
        level.total += len(items)
        level.completed += unit.completed
        for lesson in items:
            lesson.icon = BY_KEY[lesson.skill].icon
            lesson.done = lesson.key in done
            lesson.locked = False
            lesson.skipped = (unit.passed or level.mastered) and not lesson.done
            by_key[lesson.key] = lesson
            if lesson.done or lesson.skipped:
                continue
            if upcoming is None and next_exam is None:
                upcoming = lesson
            elif exam:
                # Standalone lessons outside checkpoint units remain available.
                lesson.locked = True
                locked.add(lesson.key)
        unit.ready = not any(node.locked for node in items) and unit.completed == len(items)
        if exam:
            checkpoints[exam.path_key] = unit
            if not unit.passed and not level.mastered and not upcoming and not next_exam:
                next_exam = exam
    # A level exam is due after the last checkpoint, before further lessons.
    active = next((l for l in levels.values() if l.units and not l.mastered), None)
    if active:
        if all(u.passed for u in active.units if u.exam) and any(u.exam for u in active.units):
            next_exam = Examination.objects.get(path_key=active.exam_key)
            upcoming = None
        for level in levels.values():
            if level.code > active.code:
                for unit in level.units:
                    if unit.exam:
                        for node in unit.nodes:
                            if not node.done:
                                node.locked = True
                                locked.add(node.key)
                        unit.ready = False
    for level in levels.values():
        level.percent = round(100 * level.completed / level.total) if level.total else 0
        level.ready = bool(next_exam and next_exam.path_key == level.exam_key)
    request.roadmap = {
        "levels": levels, "locked": locked, "nodes": by_key, "checks": checkpoints,
        "active_level": active or levels["C2"], "next_exam": next_exam, "next_node": upcoming,
        "cleared": cleared,
    }
    return request.roadmap


def path_page(request, stats):
    path = roadmap(request, stats["done"])
    selected = request.GET.get("level", path["active_level"].code)
    if selected not in path["levels"]:
        raise Http404
    return render(request, "path.html", {
        **path, "active": "path", "title": "Learning Path", "level": path["levels"][selected],
    })


def prepare(question):
    question.options = list(question.answers.all())
    shuffle(question.options)
    return question


def grade(exam, items, answers):
    scores = Counter()
    choices = []
    for item in items:
        value = answers.get(str(item.pk))
        answer = next((a for a in item.question.options if str(a.pk) == value), None)
        if not answer or len(answers.getlist(str(item.pk))) != 1:
            return None
        item.selected = answer
        item.solution = next(a for a in item.question.options if a.correct)
        scores[item.section] += int(answer.correct)
        choices.append((item.pk, answer.pk, int(answer.correct)))
    score = sum(scores.values())
    passed = score * 5 >= len(items) * 4
    cleared = None
    if exam.kind == "placement":
        for code in LEVELS:
            if scores[code] < 3:
                break
            cleared = code
        target = next((code for code in LEVELS if code > (cleared or "")), "C2")
        feedback = f"Recommended starting level: {target}." if cleared != "C2" else "All six placement sections cleared."
    else:
        feedback = "Passed. You can move on." if passed else "Review the corrections and try again. You need 80%."
        if passed and exam.kind == "mastery":
            cleared = exam.level_id
    return {"key": exam.path_key, "score": score, "answers": choices, "feedback": feedback,
            "cleared": cleared, "stamp": timezone.now().isoformat()}


@transaction.atomic
def save_result(user, record):
    independent = record.get("reading_exam") or record.get("grammar_exam") or record.get("listening_exam") or record.get("study_exam")
    exam = (Examination.objects.get(pk=independent, path_key=None)
            if independent else Examination.objects.get(path_key=record["key"]))
    stamp = datetime.fromisoformat(record["stamp"])
    attempt = ExamAttempt.objects.create(user=user, exam=exam, started_at=stamp, submitted_at=stamp)
    # The grader checks option membership before this batch insert.
    written = record.get("written", {})
    ExamResponse.objects.bulk_create([
        ExamResponse(attempt=attempt, item_id=item, answer_id=answer,
                     text=written.get(str(item), ""), points=points)
        for item, answer, points in record["answers"]
    ])
    return ExamResult.objects.create(attempt=attempt, score=record["score"], maximum=len(record["answers"]),
                                     feedback=record["feedback"], cleared_level_id=record["cleared"], graded_at=stamp)


@require_http_methods(["GET", "POST"])
@transaction.atomic
def assessment(request, key):
    from .views import shell
    exam = get_object_or_404(Examination, path_key=key)
    if exam.checkpoint_id:
        unit = roadmap(request, shell(request)["done"])["checks"].get(key)
        if not unit or not (unit.ready or unit.passed or unit.skipped):
            messages.info(request, "Finish the lessons in this unit before taking its checkpoint.")
            return redirect("/path/?level=" + exam.level_id)
    items = list(exam.items.select_related("question").prefetch_related("question__answers"))
    if not items:
        raise Http404
    for item in items:
        prepare(item.question)
    context = {"active": "path", "title": "Learning Path", "exam": exam, "items": items}
    if request.method == "POST":
        result = grade(exam, items, request.POST)
        if result:
            if request.user.is_authenticated:
                save_result(request.user, result)
            else:
                request.session["assessments"] = request.session.get("assessments", []) + [result]
            from .game import exam_feedback
            exam_feedback(request, exam, items, result)
            context["result"] = result
        else:
            context["error"] = "Choose one valid answer for every question."
    return render(request, "assessment.html", context)
