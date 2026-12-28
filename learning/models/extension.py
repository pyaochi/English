from django.conf import settings
from django.db import models
from .curriculum import Lesson
from .assessment import Examination


class StudySet(models.Model):
    """Additional teaching notes and ordered assessments for one stable lesson."""
    lesson = models.OneToOneField(Lesson, on_delete=models.PROTECT, related_name="studyset")
    series = models.CharField(max_length=24, db_index=True)
    topic = models.CharField(max_length=120, db_index=True)
    objective = models.TextField()
    notes = models.JSONField()
    practice = models.OneToOneField(Examination, on_delete=models.PROTECT, null=True,
                                    related_name="guided_set")
    test = models.OneToOneField(Examination, on_delete=models.PROTECT, related_name="tested_set")
    revision = models.CharField(max_length=64)

    def __str__(self):
        return self.lesson.title


class StudyMinute(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    minute = models.DateTimeField()

    class Meta:
        unique_together = ("user", "minute")
