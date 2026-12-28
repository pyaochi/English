from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_safe, require_http_methods

from . import game
from .models import StudySet, ExamResult, WordCollection
from .models.curriculum import LEVELS
from .pathway import prepare, grade, save_result
from .progress import complete, summary

SERIES = {"course":"In-depth lessons", "reading":"Reading archive",
          "listening":"Listening archive", "ielts":"IELTS workshops"}


def available():
    return StudySet.objects.select_related("lesson__unit__module__course", "test")


@require_safe
def index(request, series):
    if series not in SERIES:
        raise Http404
    level = request.GET.get("level", "")
    q = request.GET.get("q","").strip()[:100]
    rows = available().filter(series=series)
    if level in LEVELS:
        rows = rows.filter(test__level_id=level)
    if q:
        rows = rows.filter(Q(topic__icontains=q)|Q(lesson__title__icontains=q)|
                           Q(lesson__unit__module__title__icontains=q)|Q(objective__icontains=q))
    rows = rows.order_by("test__level_id","lesson__unit__module__position","lesson__position")
    page = Paginator(rows,18).get_page(request.GET.get("page"))
    done = summary(request)[0]
    if request.user.is_authenticated:
        attempted = set(ExamResult.objects.filter(attempt__user=request.user,
            attempt__exam__tested_set__series=series).values_list("attempt__exam_id",flat=True))
    else:
        attempted = {r.get("study_exam") for r in request.session.get("assessments", [])}
    finished = rows.filter(lesson__key__in=done) if series=="course" else rows.filter(test_id__in=attempted)
    total = page.paginator.count
    completed = finished.count()
    return render(request,"workshops/index.html",dict(page=page,level=level,levels=LEVELS,
                  done=done, attempted=attempted, completed=completed, remaining=total-completed,
                  q=q,series=series,series_list=SERIES,title=SERIES[series],active="practice"))


@require_http_methods(["GET","POST"])
def lesson(request,key):
    unit = get_object_or_404(available().select_related("practice"), lesson__key=key)
    section = request.GET.get("section","learn" if unit.practice else "test")
    if section not in ("learn","test"):
        raise Http404
    learning = section=="learn" and unit.practice_id
    collection = None
    if learning and unit.notes.get("collection"):
        collection = WordCollection.objects.filter(slug=unit.notes["collection"],
            entries__level_id=unit.test.level_id).first()
    exam = unit.practice if learning else unit.test
    items = list(exam.items.select_related("question").prefetch_related("question__answers"))
    if not items:
        raise Http404
    for item in items:
        prepare(item.question)
    result = error = None
    if request.method=="POST":
        result = grade(exam,items,request.POST)
        if result:
            result.update(study_exam=exam.pk,feedback=f"{unit.topic} · {exam.get_kind_display()}")
            passed = not learning and result["score"]*5 >= len(items)*4
            created = False
            with transaction.atomic():
                if request.user.is_authenticated:
                    save_result(request.user,result)
                    if passed and unit.lesson.published:
                        created = complete(request.user,unit.lesson)
                else:
                    request.session["assessments"] = request.session.get("assessments",[])+[result]
                    if passed and unit.lesson.published:
                        progress = request.session.get("progress",{})
                        created = key not in progress
                        progress.setdefault(key,timezone.now().isoformat())
                        request.session["progress"] = progress
                if unit.series=="course":
                    game.exam_feedback(request,exam,items,result,created)
            result.update(passed=passed,created=created)
        else:
            error="Choose one option for every question."
    if request.user.is_authenticated:
        scores = ExamResult.objects.filter(attempt__user=request.user,attempt__exam=exam).order_by(
            "-graded_at").values_list("score",flat=True)[:5]
    else:
        scores = [r["score"] for r in reversed(request.session.get("assessments",[]))
                  if r.get("study_exam")==exam.pk][:5]
    following = available().filter(series=unit.series,test__level_id=unit.test.level_id,
                                    pk__gt=unit.pk).order_by("pk").first()
    return render(request,"workshops/lesson.html",dict(unit=unit,entry=unit.lesson,learning=learning,
                  teaching=unit.notes.get("rule","").replace("\\n","\n"),
                  items=items,result=result,error=error,scores=scores,following=following,collection=collection,
                  title=unit.lesson.title,active=unit.lesson.skill,series_title=SERIES[unit.series]))
