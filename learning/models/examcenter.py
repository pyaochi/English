"""Exam center: tagged bank, generated papers, timed runs and graded responses."""
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from .base import Validated
from .curriculum import CEFRLevel


SIZES = (5, 10, 15, 20, 30, 50, 75, 100)


class ExamCategory(Validated):
    key = models.SlugField(unique=True)
    title = models.CharField(max_length=120)
    description = models.TextField()
    icon = models.CharField(max_length=40)
    position = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        ordering = ["position"]

    def __str__(self):
        return self.title


class ExamPaper(Validated):
    category = models.ForeignKey(ExamCategory, on_delete=models.PROTECT, related_name="papers")
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=180)
    size = models.PositiveSmallIntegerField()
    level = models.ForeignKey(CEFRLevel, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="exam_papers")
    duration_minutes = models.PositiveSmallIntegerField()
    pass_percent = models.PositiveSmallIntegerField(default=60)
    description = models.TextField()

    class Meta:
        ordering = ["category__position", "size", "level_id"]
        constraints = [
            models.CheckConstraint(condition=Q(size__in=SIZES), name="exam_paper_size"),
            models.CheckConstraint(condition=Q(pass_percent__gte=1, pass_percent__lte=100),
                                   name="exam_paper_pass"),
            models.CheckConstraint(condition=Q(duration_minutes__gt=0), name="exam_paper_duration"),
        ]

    def clean(self):
        key = self.category.key if self.category_id else ""
        if key in ("level", "mastery") and not self.level_id:
            raise ValidationError("Level and mastery papers need a CEFR level.")
        if key not in ("level", "mastery") and self.level_id:
            raise ValidationError("Only level and mastery papers set a CEFR level.")
        super().clean()

    def __str__(self):
        return self.title


class ExamBankQuestion(Validated):
    class Format(models.TextChoices):
        MC = "mc", "Multiple choice"
        GAP = "gap", "Fill in the blank"
        MATCH = "match", "Matching"
        TF = "tf", "True or false"
        CORRECTION = "correction", "Sentence correction"
        ARRANGE = "arrange", "Word arrangement"
        SHORT = "short", "Short answer"
        TRANSFORM = "transform", "Sentence transformation"
        INFLECT = "inflect", "Word inflection"
        IDENTIFY = "identify", "Identify a grammatical element"
        READING = "reading", "Reading comprehension"
        LISTENING = "listening", "Listening comprehension"
        WRITING = "writing", "Writing task"

    class Input(models.TextChoices):
        CHOICE = "choice", "Choose one"
        TYPED = "typed", "Type an answer"
        MATCH = "match", "Match parts"
        WRITING = "writing", "Extended writing"

    level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT, related_name="bank_questions")
    format = models.CharField(max_length=12, choices=Format)
    input = models.CharField(max_length=10, choices=Input)
    prompt = models.TextField()
    passage = models.TextField(blank=True)
    audio_url = models.CharField(max_length=400, blank=True)
    audio_base = models.CharField(max_length=400, blank=True)
    choices = models.JSONField(default=list, blank=True)
    parts = models.JSONField(default=list, blank=True)
    answer = models.JSONField(default=list, blank=True)
    explanation = models.TextField()
    points = models.PositiveSmallIntegerField(default=1)
    rubric = models.JSONField(default=dict, blank=True)
    source = models.CharField(max_length=180, blank=True)
    fingerprint = models.CharField(max_length=64, unique=True, editable=False)
    active = models.BooleanField(default=True)
    categories = models.ManyToManyField(ExamCategory, related_name="questions")

    class Meta:
        ordering = ["pk"]
        indexes = [models.Index(fields=["format", "active"]), models.Index(fields=["level", "active"])]
        constraints = [models.CheckConstraint(condition=Q(points__gt=0), name="bank_positive_points")]

    EXPECTED_INPUT = {
        Format.MC: Input.CHOICE, Format.TF: Input.CHOICE, Format.MATCH: Input.MATCH,
        Format.WRITING: Input.WRITING, Format.GAP: Input.TYPED, Format.CORRECTION: Input.TYPED,
        Format.ARRANGE: Input.TYPED, Format.SHORT: Input.TYPED, Format.READING: Input.TYPED,
        Format.TRANSFORM: Input.TYPED, Format.INFLECT: Input.TYPED, Format.IDENTIFY: Input.TYPED,
        Format.LISTENING: Input.TYPED,
    }

    def clean(self):
        if self.input != self.EXPECTED_INPUT.get(self.format):
            raise ValidationError("The response type does not match the question format.")
        if not self.prompt.strip() or not self.explanation.strip():
            raise ValidationError("Every question needs a prompt and explanation.")

        def text(values):
            return bool(values) and all(isinstance(v, str) and v.strip() for v in values)

        if self.input == self.Input.CHOICE:
            if (not text(self.choices) or len(self.choices) < 2
                    or len(set(self.choices)) != len(self.choices)
                    or not text(self.answer) or len(self.answer) != 1 or self.answer[0] not in self.choices):
                raise ValidationError("Choice questions need unique options and one keyed answer.")
        elif self.input == self.Input.MATCH:
            if (not text(self.parts) or not text(self.choices)
                    or len(set(self.choices)) != len(self.choices)
                    or not text(self.answer) or len(self.answer) != len(self.parts)
                    or not all(a in self.choices for a in self.answer)):
                raise ValidationError("Matching questions need parts, unique options and an answer per part.")
        elif self.input == self.Input.TYPED:
            if not text(self.answer) or len(self.answer) > 20:
                raise ValidationError("Typed questions need up to 20 non-empty accepted answers.")
            if self.answer and not text(self.answer):
                raise ValidationError("Accepted answers must be non-empty strings.")
            if self.format == self.Format.ARRANGE and (not text(self.choices) or len(self.choices) < 2):
                raise ValidationError("Word arrangement needs at least two words.")
        else:
            if not isinstance(self.rubric, dict) or not isinstance(self.rubric.get("min_words"), int) \
                    or self.rubric["min_words"] < 1:
                raise ValidationError("Writing tasks need a rubric with a word target.")
            if self.answer or self.choices or self.parts:
                raise ValidationError("Writing tasks keep their answer material in the rubric.")
        super().clean()

    def save(self, *args, **kwargs):
        from ..exam_import import fingerprint
        self.fingerprint = fingerprint(self)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.prompt[:70]


class ExamRun(Validated):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                             related_name="exam_runs")
    token = models.UUIDField(default=uuid4, unique=True, editable=False)
    paper = models.ForeignKey(ExamPaper, on_delete=models.PROTECT, related_name="runs")
    started_at = models.DateTimeField(default=timezone.now)
    deadline = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(max_length=16, blank=True, choices=[
        ("submitted", "Submitted"), ("timeout", "Time expired")])
    draft = models.JSONField(default=dict, blank=True)
    score = models.PositiveIntegerField(null=True, blank=True)
    max_score = models.PositiveIntegerField(null=True, blank=True)
    passed = models.BooleanField(null=True, blank=True)
    placement = models.CharField(max_length=2, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-started_at", "-pk"]
        indexes = [models.Index(fields=["user", "-submitted_at"]), models.Index(fields=["user", "paper"])]
        constraints = [
            models.CheckConstraint(condition=Q(deadline__gte=F("started_at")), name="exam_run_deadline"),
            models.CheckConstraint(condition=Q(submitted_at__isnull=True) | Q(submitted_at__gte=F("started_at")),
                                   name="exam_run_submitted"),
            models.CheckConstraint(condition=Q(score__isnull=True) |
                                   Q(max_score__isnull=False, score__lte=F("max_score")), name="exam_run_score"),
        ]

    def save(self, *args, **kwargs):
        self.full_clean()
        return super(Validated, self).save(*args, **kwargs)

    def __str__(self):
        return f"{self.paper.title} ({self.started_at:%Y-%m-%d})"


class ExamRunQuestion(Validated):
    run = models.ForeignKey(ExamRun, on_delete=models.CASCADE, related_name="items")
    bank_question = models.ForeignKey(ExamBankQuestion, on_delete=models.PROTECT, related_name="run_items")
    position = models.PositiveSmallIntegerField()
    snapshot = models.JSONField()

    class Meta:
        ordering = ["position"]
        unique_together = (("run", "position"), ("run", "bank_question"))
        constraints = [models.CheckConstraint(condition=Q(position__gt=0), name="exam_item_position")]

    def __str__(self):
        return f"{self.run_id}: {self.position}"


class ExamRunResponse(Validated):
    run = models.ForeignKey(ExamRun, on_delete=models.CASCADE, related_name="responses")
    item = models.OneToOneField(ExamRunQuestion, on_delete=models.CASCADE, related_name="response")
    response = models.JSONField(default=str, blank=True)
    is_correct = models.BooleanField(default=False)
    points = models.PositiveSmallIntegerField(default=0)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["item__position"]
        constraints = [models.CheckConstraint(condition=Q(points__gte=0), name="exam_response_points")]

    def validate_relationships(self):
        if self.item_id and self.run_id and self.item.run_id != self.run_id:
            raise ValidationError("Response item belongs to a different run.")
        if self.item_id and self.points > (self.item.snapshot or {}).get("points", 0):
            raise ValidationError("Score exceeds the question's value.")
