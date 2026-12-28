from django.conf import settings
from django.db import models
from .base import Validated


class IELTSPractice(Validated):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    track = models.CharField(max_length=12, choices=[("academic", "Academic"), ("general", "General Training")])
    activity = models.SlugField()
    answers = models.JSONField()
    draft = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["user", "track", "activity", "-id"])]
