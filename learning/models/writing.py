from django.db import models

from .base import Owned, Titled
from .curriculum import CEFRLevel


class WritingTask(Titled):
    slug = models.SlugField(unique=True)
    level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT)
    lesson = models.TextField()
    prompt = models.TextField()
    template = models.TextField()
    sample = models.TextField()
    vocabulary = models.TextField()
    revision = models.TextField()
    keywords = models.TextField()
    target = models.PositiveIntegerField()
    grammar = models.TextField(blank=True)
    analysis = models.TextField(blank=True)
    rubric = models.JSONField(default=list, blank=True)

    class Meta(Titled.Meta):
        ordering = ["position", "pk"]


class WritingEntry(Owned):
    task = models.ForeignKey(WritingTask, on_delete=models.PROTECT)
    body = models.TextField(max_length=12000)
    created = models.DateTimeField()
    feedback = models.JSONField(blank=True, default=dict)
    words = models.PositiveIntegerField()

    class Meta:
        ordering = ["-created", "-pk"]
        indexes = [models.Index(fields=["user", "task", "-created"])]
