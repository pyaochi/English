from uuid import uuid4

from django.db import models

from .base import Owned, Titled
from .curriculum import CEFRLevel


class SpeakingLesson(Titled):
    slug = models.SlugField(unique=True)
    level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT)
    focus = models.TextField()
    practice = models.TextField()
    examples = models.JSONField()
    prompts = models.JSONField()
    repeat = models.BooleanField(default=False)


class SpeakingSession(Owned):
    token = models.UUIDField(default=uuid4, unique=True)
    lesson = models.ForeignKey(SpeakingLesson, on_delete=models.PROTECT)
    turns = models.JSONField(default=list, blank=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated"]
        indexes = [models.Index(fields=["user", "lesson", "-updated"])]
