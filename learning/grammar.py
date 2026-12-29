import re

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from .models import Bookmark, CEFRLevel, ExamResult, GrammarGuide
from .enrichment import guide_cards
from .pathway import grade, prepare, save_result
from .progress import LESSON_XP, complete


def guides():
    return GrammarGuide.objects.filter(lesson__published=True).select_related(
        "lesson__unit__module__course__level"
    ).order_by("lesson__unit__module__course__level_id", "lesson__position", "pk")


def context(**kwargs):
    return {"title": "Grammar", "active": "grammar", **kwargs}


@require_safe
def library(request):
    from .views import shell
    request.learning_stats = shell(request)
    all_guides = guides()
    query = request.GET.get("q", "").strip()[:120]
    level = request.GET.get("level", "")
    topic = request.GET.get("topic", "")
    done = request.learning_stats["done"]
    selected = all_guides
    if level:
        selected = selected.filter(lesson__unit__module__course__level_id=level)
    if topic:
        selected = selected.filter(topic=topic)
    for word in re.findall(r"\w+", query)[:12]:
        selected = selected.filter(
            Q(lesson__title__icontains=word) | Q(topic__icontains=word) |
            Q(objective__icontains=word) | Q(detail__icontains=word) |
            Q(lesson__concept__icontains=word) | Q(lesson__example__icontains=word)
            | Q(lesson__task__icontains=word) | Q(lesson__unit__module__course__level_id=word.upper())
        )
    return render(request, "grammar/library.html", context(
        guides=Paginator(selected, 12).get_page(request.GET.get("page")),
        levels=CEFRLevel.objects.all(), level=level, topic=topic, query=query,
        topics=all_guides.values_list("topic", flat=True).order_by("topic").distinct(),
        total=all_guides.count(), mastered=all_guides.filter(lesson__key__in=done).count(),
    ))


@require_http_methods(["GET", "POST"])
def guide_page(request, key):
    guide = get_object_or_404(guides(), lesson__key=key)
    lesson = guide.lesson
    questions = list(lesson.exercises.get(position=1).questions.prefetch_related("answers"))
    for question in questions:
        prepare(question)
        correct = next(a for a in question.options if a.correct)
        wrong = next(a for a in question.options if not a.correct)
        question.good = question.prompt.replace("___", correct.text)
        question.bad = question.prompt.replace("___", wrong.text)
        if request.method == "POST":
            question.right = request.POST.getlist(str(question.pk)) == [str(correct.pk)]
    if request.user.is_authenticated:
        scores = ExamResult.objects.filter(attempt__user=request.user, attempt__exam_id__in=[
            guide.quiz_id, guide.assessment_id]).order_by("-graded_at").select_related("attempt")[:5]
        bookmarked = Bookmark.objects.filter(user=request.user, lesson=lesson).exists()
    else:
        scores = []
        bookmarked = False
    return render(request, "grammar/guide.html", context(
        guide=guide, lesson=lesson, examples=lesson.example.split("|"), questions=questions,
        checked=request.method == "POST", scores=scores, bookmarked=bookmarked,
        cards=guide_cards().get(lesson.key),
    ))


@require_http_methods(["GET", "POST"])
@transaction.atomic
def test(request, key, mode):
    if mode not in ("quiz", "assessment"):
        raise Http404
    guide = get_object_or_404(guides(), lesson__key=key)
    exam = getattr(guide, mode)
    items = list(exam.items.select_related("question").prefetch_related("question__answers"))
    if not items:
        raise Http404
    for item in items:
        prepare(item.question)
    data = context(guide=guide, mode=mode, items=items, exam=exam)
    if request.method == "POST":
        result = grade(exam, items, request.POST)
        if not result:
            data["error"] = "Choose a valid answer for each question."
        else:
            result["grammar_exam"] = exam.pk
            passed = mode == "assessment" and result["score"] * 5 >= len(items) * 4
            if mode == "quiz":
                result["feedback"] = "Review the explanations, then try the full assessment."
            created = False
            if request.user.is_authenticated:
                with transaction.atomic():
                    save_result(request.user, result)
                    if passed:
                        created = complete(request.user, guide.lesson)
            else:
                request.session["assessments"] = request.session.get("assessments", []) + [result]
                if passed:
                    progress = request.session.get("progress", {})
                    created = key not in progress
                    progress.setdefault(key, timezone.now().isoformat())
                    request.session["progress"] = progress
            from .game import exam_feedback
            exam_feedback(request, exam, items, result, created)
            if created:
                messages.success(request, f"Grammar lesson complete! +{LESSON_XP} XP")
            data["result"] = result
    return render(request, "grammar/test.html", data)
