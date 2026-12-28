from uuid import uuid4
from django.conf import settings
from django.db import models
from .base import Validated


class IELTSMock(Validated):
    token = models.UUIDField(default=uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    track = models.CharField(max_length=12)
    mode = models.CharField(max_length=12)
    created = models.DateTimeField(auto_now_add=True)
    stage = models.CharField(max_length=12)
    started = models.DateTimeField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    completed = models.DateTimeField(null=True, blank=True)
    answers = models.JSONField(default=dict, blank=True)
    results = models.JSONField(default=dict, blank=True)
    overall = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["user", "track", "mode", "-id"])]
