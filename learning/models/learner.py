from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .base import Owned, Validated
from .curriculum import CEFRLevel, Lesson, VocabularyEntry


class WordState(Owned):
    word = models.ForeignKey(VocabularyEntry, on_delete=models.CASCADE)
    saved = models.BooleanField(default=False)
    favorite = models.BooleanField(default=False)
    difficult = models.BooleanField(default=False)
    note = models.TextField(blank=True, max_length=3000)
    stage = models.PositiveSmallIntegerField(default=0)
    due = models.DateField(null=True, blank=True)
    reviewed = models.DateField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    mistakes = models.PositiveIntegerField(default=0)
    delayed_reviews = models.PositiveIntegerField(default=0)
    lapses = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("user", "word")
        indexes = [models.Index(fields=["user", "due"])]


class WordAttempt(Owned):
    mode = models.CharField(max_length=20)
    date = models.DateField(default=timezone.localdate)
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    token = models.UUIDField(unique=True)

    class Meta:
        indexes = [models.Index(fields=["user", "mode", "date"])]
        constraints = [
            models.CheckConstraint(condition=Q(total__gt=0, score__lte=F("total")), name="word_score"),
            models.UniqueConstraint(fields=["user", "date"], condition=Q(mode="daily"),
                                    name="one_daily_word_attempt"),
        ]


class Profile(Validated):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=100, blank=True)
    level = models.ForeignKey(CEFRLevel, null=True, blank=True, on_delete=models.PROTECT)
    native_language = models.CharField(max_length=60, blank=True)
    game = models.JSONField(default=dict, blank=True)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, raw, **kwargs):
    if created and not raw:
        Profile.objects.get_or_create(user=instance)


class LessonProgress(Owned):
    lesson = models.ForeignKey(Lesson, on_delete=models.PROTECT, related_name="progress")
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    checkpoint = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("user", "lesson")
        indexes = [models.Index(fields=["user", "-completed_at"])]
        constraints = [
            models.CheckConstraint(condition=Q(completed_at__gte=F("started_at")) |
                                   Q(completed_at__isnull=True), name="progress_dates")
        ]


class Bookmark(Owned):
    lesson = models.ForeignKey(Lesson, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "lesson")
        indexes = [models.Index(fields=["user", "-created_at"])]


class PersonalNote(Owned):
    lesson = models.ForeignKey(Lesson, on_delete=models.PROTECT)
    body = models.TextField(max_length=10000)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "lesson")


class XPEvent(Validated):
    progress = models.OneToOneField(LessonProgress, on_delete=models.CASCADE)
    points = models.PositiveIntegerField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(points__gt=0), name="positive_xp")]

    def validate_relationships(self):
        if self.progress_id and not self.progress.completed_at:
            raise ValidationError("XP requires a completed lesson.")


class DailyActivity(Owned):
    """One qualifying date per learner. Streaks derive from consecutive rows."""
    day = models.DateField()

    class Meta:
        unique_together = ("user", "day")
        ordering = ["-day"]


class Achievement(Validated):
    code = models.SlugField(unique=True)
    title = models.CharField(max_length=120)
    description = models.TextField()
    lessons_required = models.PositiveIntegerField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(lessons_required__gt=0),
                                              name="positive_threshold")]

    def __str__(self):
        return self.title


class UserAchievement(Owned):
    achievement = models.ForeignKey(Achievement, on_delete=models.PROTECT)
    earned_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("user", "achievement")


class LearningGoal(Owned):
    metric = models.CharField(max_length=12, choices={"xp": "XP", "lessons": "Lessons"})
    target = models.PositiveIntegerField()
    starts_on = models.DateField(default=timezone.localdate)
    ends_on = models.DateField()

    class Meta:
        indexes = [models.Index(fields=["user", "ends_on"])]
        constraints = [
            models.CheckConstraint(condition=Q(target__gt=0), name="positive_goal"),
            models.CheckConstraint(condition=Q(ends_on__gte=F("starts_on")), name="goal_dates"),
        ]


class Conversation(Owned):
    title = models.CharField(max_length=180)
    lesson = models.ForeignKey(Lesson, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "-created_at"])]


class TutorMessage(Validated):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=12, choices={"user": "Learner", "assistant": "Tutor"})
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["conversation", "id"])]
