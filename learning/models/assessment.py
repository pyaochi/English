from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from .base import Ordered, Owned, Validated
from .curriculum import Answer, CEFRLevel, Question, Unit


class Examination(Validated):
    path_key = models.SlugField(unique=True, null=True, blank=True)
    checkpoint = models.OneToOneField(Unit, on_delete=models.PROTECT, null=True, blank=True,
                                      related_name="checkpoint_exam")
    title = models.CharField(max_length=180)
    kind = models.CharField(max_length=16, choices={
        "placement": "Placement", "quiz": "Quiz", "assessment": "Assessment",
        "mastery": "Mastery", "academic": "IELTS Academic", "general": "IELTS General Training",
    })
    level = models.ForeignKey(CEFRLevel, null=True, blank=True, on_delete=models.PROTECT)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    questions = models.ManyToManyField(Question, through="ExamQuestion")

    class Meta:
        constraints = [models.CheckConstraint(
            condition=Q(duration_minutes__isnull=True) | Q(duration_minutes__gt=0),
            name="positive_duration",
        )]

    def __str__(self):
        return self.title


class ListeningTrack(Validated):
    exam = models.OneToOneField(Examination, on_delete=models.CASCADE, related_name="listening_track")
    slug = models.SlugField(unique=True)
    genre = models.CharField(max_length=60)
    strategy = models.TextField()
    cues = models.JSONField()
    accents = models.CharField(max_length=120)
    seconds = models.PositiveIntegerField()

    def __str__(self):
        return self.exam.title


class ReadingPaper(Validated):
    exam = models.OneToOneField(Examination, on_delete=models.CASCADE, related_name="reading_paper")
    slug = models.SlugField(unique=True)
    genre = models.CharField(max_length=60)
    skill = models.CharField(max_length=40)
    length = models.CharField(max_length=10, choices=[(s, s.title()) for s in ("short", "medium", "long")])
    passage = models.TextField()

    def __str__(self):
        return self.exam.title


class ExamQuestion(Ordered):
    exam = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="items")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    section = models.CharField(max_length=60, blank=True)
    points = models.PositiveIntegerField(default=1)

    class Meta(Ordered.Meta):
        unique_together = (("exam", "position"), ("exam", "question"))
        constraints = Ordered.Meta.constraints + [
            models.CheckConstraint(condition=Q(points__gt=0), name="positive_item_points")
        ]


class ExamAttempt(Owned):
    exam = models.ForeignKey(Examination, on_delete=models.PROTECT, related_name="attempts")
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["user", "exam", "-started_at"])]
        constraints = [models.CheckConstraint(
            condition=Q(submitted_at__isnull=True) | Q(submitted_at__gte=F("started_at")),
            name="exam_dates",
        )]


class ExamResponse(Validated):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name="responses")
    item = models.ForeignKey(ExamQuestion, on_delete=models.PROTECT)
    answer = models.ForeignKey(Answer, null=True, blank=True, on_delete=models.PROTECT)
    text = models.TextField(blank=True)
    points = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        unique_together = ("attempt", "item")
        constraints = [models.CheckConstraint(
            condition=(Q(answer__isnull=False, text="") | (Q(answer__isnull=True) & ~Q(text=""))),
            name="one_response_format",
        )]

    def validate_relationships(self):
        if not self.item_id or not self.attempt_id:
            return
        if self.item.exam_id != self.attempt.exam_id:
            raise ValidationError("Question does not belong to this examination.")
        if self.answer_id and self.answer.question_id != self.item.question_id:
            raise ValidationError("Answer does not belong to this question.")
        if isinstance(self.points, int) and self.points > self.item.points:
            raise ValidationError("Score exceeds the question's value.")


class ExamResult(Validated):
    cleared_level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT, null=True, blank=True)
    attempt = models.OneToOneField(ExamAttempt, on_delete=models.CASCADE, related_name="result")
    score = models.PositiveIntegerField()
    maximum = models.PositiveIntegerField()
    feedback = models.TextField(blank=True)
    graded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=Q(maximum__gt=0, score__lte=F("maximum")), name="result_range",
        )]

    def validate_relationships(self):
        if self.attempt_id:
            if not self.attempt.submitted_at:
                raise ValidationError("Submit the attempt before grading.")
            if self.graded_at and self.graded_at < self.attempt.submitted_at:
                raise ValidationError("Grading cannot precede submission.")


BANDS = tuple(Decimal(i) / 2 for i in range(19))


class IELTSAssessment(Validated):
    result = models.OneToOneField(ExamResult, on_delete=models.CASCADE, related_name="ielts")
    listening = models.DecimalField(max_digits=2, decimal_places=1)
    reading = models.DecimalField(max_digits=2, decimal_places=1)
    writing = models.DecimalField(max_digits=2, decimal_places=1)
    speaking = models.DecimalField(max_digits=2, decimal_places=1)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=Q(listening__in=BANDS, reading__in=BANDS, writing__in=BANDS, speaking__in=BANDS),
            name="ielts_half_bands",
        )]

    def validate_relationships(self):
        if self.result_id and self.result.attempt.exam.kind not in ("academic", "general"):
            raise ValidationError("IELTS bands require an IELTS examination.")

    @property
    def overall(self):
        total = self.listening + self.reading + self.writing + self.speaking
        return (Decimal(total) / 2).quantize(Decimal("1"), rounding=ROUND_HALF_UP) / 2
