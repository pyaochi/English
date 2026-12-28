from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import (
    Achievement, DailyActivity, Lesson, LessonProgress, UserAchievement, XPEvent,
)

LESSON_XP = 10


@transaction.atomic
def complete(user, lesson, stamp=None):
    """Serialize awards per learner; a repeated POST is a review."""
    get_user_model().objects.select_for_update().get(pk=user.pk)
    stamp = stamp or timezone.now()
    progress, _ = LessonProgress.objects.get_or_create(
        user=user, lesson=lesson, defaults={"started_at": stamp},
    )
    if progress.completed_at:
        return False
    progress.completed_at = stamp
    progress.save(update_fields=["completed_at"])
    XPEvent.objects.create(progress=progress, points=LESSON_XP)
    DailyActivity.objects.get_or_create(user=user, day=stamp.date())
    count = LessonProgress.objects.filter(user=user, completed_at__isnull=False).count()
    eligible = Achievement.objects.filter(lessons_required__lte=count)
    for badge in eligible.exclude(userachievement__user=user):
        UserAchievement.objects.create(user=user, achievement=badge, earned_at=stamp)
    return True


def guest_history(session):
    return {key: datetime.fromisoformat(value)
            for key, value in session.get("progress", {}).items()}


def import_guest(session, user):
    if game := session.get("game"):
        user.profile.game = game
        user.profile.save(update_fields=["game"])
        for day in game.get("days", []):
            DailyActivity.objects.get_or_create(user=user, day=date.fromisoformat(day))
    history = guest_history(session)
    lessons = Lesson.objects.in_bulk(history, field_name="key")
    for key, stamp in sorted(history.items(), key=lambda pair: pair[1]):
        if key in lessons:
            complete(user, lessons[key], stamp)


def streak(days):
    """Consume distinct UTC days newest first, stopping at the first gap."""
    cursor = timezone.localdate()
    length = 0
    for day in days:
        if length == 0 and day == cursor - timedelta(days=1):
            cursor = day
        if day != cursor:
            break
        length += 1
        cursor -= timedelta(days=1)
    return length


def summary(request):
    from .game import bonus, state
    game = state(request)
    if request.user.is_authenticated:
        progress = LessonProgress.objects.filter(user=request.user, completed_at__isnull=False)
        done = set(progress.values_list("lesson__key", flat=True))
        xp = progress.aggregate(total=Sum("xpevent__points", default=0))["total"]
        days = DailyActivity.objects.filter(user=request.user).values_list("day", flat=True)
        return done, xp + bonus(game), streak(days.iterator(chunk_size=32))
    history = guest_history(request.session)
    days = {stamp.date() for stamp in history.values()}
    days.update(date.fromisoformat(d) for d in game.get("days", []))
    return set(history), len(history) * LESSON_XP + bonus(game), streak(sorted(days, reverse=True))
