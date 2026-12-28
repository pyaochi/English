"""Student dashboard queries and preferences, scoped to the current session."""
from datetime import timedelta

from django import forms
from django.db.models import Count, F, Q, Sum
from django.utils import timezone

from .catalog import SKILLS
from .models import (
    Achievement, CEFRLevel, DailyActivity, ExamResult, LearningGoal, Lesson, LessonProgress, UserAchievement,
)
from .progress import LESSON_XP, guest_history
from .pathway import roadmap


class Preferences(forms.Form):
    display_name = forms.CharField(max_length=100, required=False)
    native_language = forms.CharField(max_length=60, required=False)
    level = forms.ModelChoiceField(queryset=CEFRLevel.objects.all(), label="Current CEFR level",
                                   required=False, empty_label="Use recommended course level")
    target = forms.IntegerField(label="Daily XP goal", min_value=1, max_value=10000)


def preferences(request):
    if not request.user.is_authenticated:
        return {"target": LESSON_XP, **request.session.get("preferences", {})}
    profile = request.user.profile
    goal = LearningGoal.objects.filter(
        user=request.user, metric="xp", starts_on=F("ends_on"), starts_on__lte=timezone.localdate()
    ).order_by("-starts_on", "-pk").first()
    return {"display_name": profile.display_name, "native_language": profile.native_language,
            "level": profile.level_id, "target": goal.target if goal else LESSON_XP}


def save_preferences(user, values):
    profile = user.profile
    profile.display_name = values["display_name"]
    profile.native_language = values["native_language"]
    profile.level_id = values["level"]
    profile.save(update_fields=["display_name", "native_language", "level"])
    today = timezone.localdate()
    goals = LearningGoal.objects.filter(user=user, metric="xp", starts_on=today, ends_on=today)
    goal = goals.last() or LearningGoal(user=user, metric="xp", starts_on=today, ends_on=today)
    goal.target = values["target"]
    goal.save()


def results(user):
    if not user.is_authenticated:
        return ExamResult.objects.none()
    return ExamResult.objects.filter(attempt__user=user).select_related(
        "attempt__exam", "ielts").order_by("-graded_at", "-pk")


def activity(request, monday, today):
    if request.user.is_authenticated:
        completed = LessonProgress.objects.filter(user=request.user, completed_at__isnull=False)
        recent = completed.order_by("-completed_at", "-pk").values(
            "completed_at", "lesson__title", "lesson__key", "lesson__published", "xpevent__points")[:5]
        today_xp = completed.filter(completed_at__date=today).aggregate(
            total=Sum("xpevent__points", default=0))["total"]
        dates = DailyActivity.objects.filter(user=request.user, day__range=(monday, today))
        return recent, today_xp, set(dates.values_list("day", flat=True))
    history = guest_history(request.session)
    latest = sorted(history.items(), key=lambda pair: pair[1], reverse=True)[:5]
    lookup = Lesson.objects.filter(published=True).in_bulk([k for k, _ in latest], field_name="key")
    recent = [{"completed_at": time, "lesson__title": lookup[key].title,
             "lesson__key": key, "lesson__published": True, "xpevent__points": LESSON_XP}
              for key, time in latest if key in lookup]
    dates = [time.date() for time in history.values()]
    return recent, dates.count(today) * LESSON_XP, set(dates)


def overview(request, lessons, done):
    prefs = preferences(request)
    level = CEFRLevel.objects.filter(pk=prefs["level"]).first() if prefs.get("level") else None
    path = roadmap(request, done)
    exam = path["next_exam"]
    next_lesson = path["next_node"]
    if exam:
        current = path["checks"].get(exam.path_key) or path["active_level"].units[-1]
        next_lesson = current.nodes[0]
    if not next_lesson:
        next_lesson = lessons.first()
    unit = next_lesson.unit if next_lesson else None
    course = unit.module.course if unit else None
    keys = list(lessons.filter(unit=unit).values_list("key", flat=True))
    count = len(done.intersection(keys))
    grouped = Lesson.objects.filter(published=True).order_by().values("skill").annotate(
        total=Count("pk"), completed=Count("pk", filter=Q(key__in=done)))
    counts = {row["skill"]: row for row in grouped}
    skills = []
    for skill in SKILLS:
        row = counts.get(skill.key, {"total": 0, "completed": 0})
        skills.append({"skill": skill, "total": row["total"], "count": row["completed"],
                       "percent": round(100 * row["completed"] / row["total"]) if row["total"] else 0})
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    recent, today_xp, dates = activity(request, monday, today)
    from .game import bonus, state, challenges
    game = state(request)
    today_xp += bonus(game, today)
    week = [monday + timedelta(days=i) for i in range(7)]
    dates.update(day for day in week if day.isoformat() in game.get("days", []))
    earned = (dict(UserAchievement.objects.filter(user=request.user).values_list(
        "achievement_id", "earned_at")) if request.user.is_authenticated else {})
    awards = [{"badge": badge, "earned": earned.get(badge.pk) or
               (not request.user.is_authenticated and len(done) >= badge.lessons_required)}
              for badge in Achievement.objects.order_by("lessons_required", "pk")]
    history = results(request.user)
    bands = list(history.filter(ielts__isnull=False)[:2])
    return {
        **challenges(request, game, dates),
        "unit": unit, "course": course, "current_level": level or path["active_level"],
        "next_exam": exam,
        "upcoming": next_lesson.key if next_lesson else None, "recommended": next_lesson,
        "count": count, "total": len(keys), "finished": path["cleared"] == "C2" or (bool(keys) and len(keys) == count),
        "percent": round(100 * count / len(keys)) if keys else 0,
        "skill_progress": skills, "overall_total": sum(s["total"] for s in skills),
        "overall_count": sum(s["count"] for s in skills),
        "recent": recent, "goal": prefs["target"], "today_xp": today_xp,
        "goal_percent": min(100, round(100 * today_xp / prefs["target"])),
        "week": week, "dates": dates, "today": today,
        "awards": awards, "earned_count": sum(bool(a["earned"]) for a in awards),
        "results": history[:3], "latest_band": bands[0] if bands else None,
        "previous_band": bands[1] if len(bands) > 1 else None,
    }
