"""Private account analytics. Independent practice never grants pathway credit."""
from collections import Counter, defaultdict
from datetime import timedelta
from statistics import mean

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .models import (ExamResponse, ExamResult, ExamRun, ExamRunResponse, IELTSMock,
                     Lesson, LessonProgress, SpeakingSession, StudyMinute, WordAttempt, WordState, WritingEntry)
from .models.curriculum import LEVELS, SKILL_NAMES
from .pathway import credits


@require_POST
def minute(request):
    if not request.user.is_authenticated:
        return HttpResponse(status=403)
    StudyMinute.objects.get_or_create(user=request.user,
        minute=timezone.now().replace(second=0, microsecond=0))
    return HttpResponse(status=204)


def averages(scores):
    return f"{mean(scores):.0f}%" if scores else "—"


def comparison(dated_scores, today, length):
    """Use two disjoint calendar windows; missing evidence is never a zero score."""
    recent, previous = [], []
    for day, score in dated_scores:
        age = (today - day).days
        if 0 <= age < length:
            recent.append(score)
        elif length <= age < 2 * length:
            previous.append(score)
    change = None
    if recent and previous:
        change = f"{mean(recent) - mean(previous):+.1f} pp"
    return dict(current=averages(recent), previous=averages(previous), change=change,
                count=len(recent), prior_count=len(previous))


@login_required(login_url="/login/")
@never_cache
@require_safe
def report(request):
    user = request.user
    today = timezone.localdate()
    lessons = Lesson.objects.filter(published=True)
    history = LessonProgress.objects.filter(user=user, completed_at__isnull=False, lesson__published=True)
    by_level = "unit__module__course__level_id"
    totals = Counter(lessons.values_list(by_level, flat=True))
    finished = Counter(history.values_list("lesson__"+by_level, flat=True))
    levels = [(l, finished[l], totals[l]-finished[l]) for l in LEVELS]
    days = Counter(history.values_list("completed_at__date",flat=True))
    minutes = Counter(StudyMinute.objects.filter(user=user, minute__date__gte=today-timedelta(days=29))
                      .values_list("minute__date",flat=True))
    results = ExamResult.objects.filter(attempt__user=user, ielts__isnull=True)
    runs = ExamRun.objects.filter(user=user, submitted_at__isnull=False, max_score__gt=0)
    attempts = list(results.values_list("graded_at","score","maximum","attempt__exam__title"))
    attempts.extend(runs.values_list("submitted_at","score","max_score","paper__title"))
    attempts = sorted([(stamp, 100*score/maximum, title) for stamp,score,maximum,title in attempts
                       if score is not None and maximum], key=lambda row: row[0], reverse=True)
    periods = []
    dated = [(timezone.localdate(stamp), score) for stamp,score,_ in attempts]
    for length in (1, 7, 30):
        start = today-timedelta(days=length-1)
        trend = comparison(dated,today,length)
        periods.append((length, sum(n for d,n in days.items() if start<=d<=today),
                        sum(n for d,n in minutes.items() if start<=d<=today), trend))

    marks = defaultdict(list)
    misses = Counter()
    links = {}
    suggestions = []
    responses = ExamResponse.objects.filter(attempt__user=user, points__isnull=False,
        attempt__result__isnull=False).values_list(
            "item__question__exercise__lesson__skill", "item__question__exercise__lesson__title",
            "item__exam__reading_paper__slug", "item__exam__listening_track__slug",
            "item__exam__tested_set__topic", "item__section", "points", "item__points",
            "item__exam__title", "item__question__exercise__lesson__key", "attempt__result__graded_at__date")
    for skill,title,reading,listening,topic,section,points,maximum,exam,key,day in responses.iterator():
        skill = "reading" if reading else "listening" if listening else skill
        if not skill or not maximum:
            continue
        marks[skill].append((day,100*points/maximum))
        if points < maximum:
            label = exam if reading or listening else topic or title or section
            misses[skill,label] += 1
            if reading or listening:
                links[skill,label] = f"/{skill}/{reading or listening}/"
            elif key and key.startswith("plus-"):
                links[skill,label] = reverse("study-set",args=[key])
    for snapshot,points,day in ExamRunResponse.objects.filter(run__user=user,
            run__submitted_at__isnull=False).values_list("item__snapshot","points","run__submitted_at__date").iterator():
        skill = snapshot.get("skill")
        skill = {"sentence":"grammar","spelling":"vocabulary"}.get(skill,skill)
        if not skill or not snapshot.get("points") or snapshot.get("input")=="writing":
            continue
        marks[skill].append((day,100*points/snapshot["points"]))
        if points < snapshot["points"]:
            misses[skill,snapshot.get("rubric",{}).get("topic") or snapshot["prompt"]] += 1
    skills = []
    for name in SKILL_NAMES:
        items = marks[name.lower()]
        skills.append((name,len(items),averages([score for _,score in items]),comparison(items,today,30)))
    for skill in ("grammar","reading","listening","vocabulary","speaking","writing"):
        worst = next(((topic,n) for (key,topic),n in misses.most_common() if key==skill), None)
        if worst:
            topic, n = worst
            suggestions.append((skill.title(), f"Missed answers: {n} · {topic}",
                                links.get((skill,topic), f"/{skill}/")))

    words = WordState.objects.filter(user=user)
    delayed = sum(w.delayed_reviews for w in words)
    forgotten = sum(w.lapses for w in words)
    due = sum(1 for w in words if w.due and w.due <= today)
    established = sum(w.stage >= 5 for w in words)
    vocab_scores = [(day,100*score/total) for day,score,total in
        WordAttempt.objects.filter(user=user).exclude(mode__in=("cards","review"))
        .values_list("date","score","total") if total]
    if due:
        suggestions.insert(0,("Vocabulary",f"{due} words due for review.", "/vocabulary/play/review/"))
    difficult = list(words.filter(mistakes__gte=2).order_by("-mistakes","word__term")
                     .values_list("word__term",flat=True)[:5])
    if difficult:
        suggestions.append(("Vocabulary", "Practise repeated misses: "+", ".join(difficult),
                            "/vocabulary/?list=recurring"))
    writing = WritingEntry.objects.filter(user=user).exclude(feedback={})
    latest = writing.first()
    drafts = {}
    for task_id, feedback, size in writing.values_list("task_id","feedback","words").iterator():
        if size and isinstance(feedback.get("errors"),int):
            drafts.setdefault(task_id, (feedback["errors"],size))
    word_count = sum(size for _,size in drafts.values())
    flag_rate = (100*sum(errors for errors,_ in drafts.values())/word_count if word_count else None)
    if latest and latest.feedback.get("errors"):
        suggestions.append(("Writing", f"Review {latest.feedback['errors']} possible issues in your latest submission.",
                            reverse("writing-entry",args=[latest.pk])))
    speaking = SpeakingSession.objects.filter(user=user).exclude(turns=[])
    completed = turns = 0
    for answers,prompts in speaking.values_list("turns","lesson__prompts").iterator():
        completed += len(answers)==len(prompts)
        turns += len(answers)
    last = speaking.select_related("lesson").first()
    if last:
        tip = last.turns[-1].get("feedback")
        if tip:
            suggestions.append(("Speaking",tip,reverse("speaking-task",args=[last.lesson.slug])))
    mock = IELTSMock.objects.filter(user=user,completed__isnull=False).order_by("-completed").first()
    if mock:
        bands = [(r["band"],skill) for skill,r in mock.results.items()
                 if skill in ("listening","reading","writing","speaking") and
                 isinstance(r,dict) and isinstance(r.get("band"),(int,float))]
        if bands:
            band,skill = min(bands)
            suggestions.append(("IELTS practice",f"Revisit {skill}: estimated band {band:g} on your latest mock.",
                                reverse("mock-report",args=[mock.token])))
    return render(request,"insights.html",dict(title="Learning insights",active="progress",
        cleared=credits(request)[1], due=due, established=established,
        vocab_trend=comparison(vocab_scores,today,30), flag_rate=flag_rate, rated_tasks=len(drafts),
        finished_sessions=completed, turns=turns,
        levels=levels,periods=periods,skills=skills,attempts=attempts[:10],total=len(attempts),
        average=averages([s for _,s,_ in attempts]),suggestions=suggestions,
        writing=writing.count(),speaking=speaking.count(),delayed=delayed,remembered=delayed-forgotten))
