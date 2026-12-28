from django.db import models

from .base import Ordered, Titled, Validated


LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
SKILL_NAMES = ("Grammar", "Vocabulary", "Reading", "Writing", "Speaking", "Listening")


class CEFRLevel(Validated):
    code = models.CharField(primary_key=True, max_length=2, choices=[(c, c) for c in LEVELS])
    name = models.CharField(max_length=60)

    class Meta:
        ordering = ["code"]
        constraints = [models.CheckConstraint(condition=models.Q(code__in=LEVELS), name="valid_cefr")]

    def __str__(self):
        return f"{self.code} · {self.name}"


class Course(Titled):
    level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT, related_name="courses")
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    class Meta(Titled.Meta):
        unique_together = ("level", "position")


class Module(Titled):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")

    class Meta(Titled.Meta):
        unique_together = ("course", "position")


class Unit(Titled):
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="units")

    class Meta(Titled.Meta):
        unique_together = ("module", "position")


class Lesson(Titled):
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="lessons")
    key = models.SlugField(unique=True)
    skill = models.CharField(max_length=16, choices=[(n.lower(), n) for n in SKILL_NAMES])
    concept = models.TextField()
    example = models.TextField()
    task = models.TextField()
    published = models.BooleanField(default=False)

    class Meta(Titled.Meta):
        unique_together = ("unit", "position")
        indexes = [models.Index(fields=["skill", "published", "id"])]


class Exercise(Titled):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="exercises")
    instructions = models.TextField()

    class Meta(Titled.Meta):
        unique_together = ("lesson", "position")


class GrammarGuide(Validated):
    lesson = models.OneToOneField(Lesson, related_name="guide", on_delete=models.CASCADE)
    topic = models.CharField(max_length=64, db_index=True)
    objective = models.TextField()
    detail = models.TextField()
    independent = models.TextField(blank=True)
    solution = models.TextField(blank=True)
    summary = models.TextField(blank=True)
    quiz = models.OneToOneField("Examination", related_name="grammar_quiz", on_delete=models.PROTECT)
    assessment = models.OneToOneField("Examination", related_name="grammar_test", on_delete=models.PROTECT)

    def __str__(self):
        return self.lesson.title


class Question(Ordered):
    class Kind(models.TextChoices):
        CHOICE = "choice", "Multiple choice"
        GAP = "gap", "Fill the gap"
        MATCH = "match", "Matching"
        ORDER = "order", "Sentence construction"
        BOOLEAN = "boolean", "True or false"
        TEXT = "text", "Free response"
        AUDIO = "audio", "Listening"
        READING = "reading", "Reading"

    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="questions")
    kind = models.CharField(max_length=12, choices=Kind)
    prompt = models.TextField()
    passage = models.TextField(blank=True)
    audio_url = models.URLField(blank=True)
    explanation = models.TextField(blank=True)

    class Meta(Ordered.Meta):
        unique_together = ("exercise", "position")

    def __str__(self):
        return self.prompt[:70]


class Answer(Ordered):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    text = models.TextField()
    match_text = models.TextField(blank=True)
    correct = models.BooleanField(default=False)

    class Meta(Ordered.Meta):
        unique_together = ("question", "position")

    def __str__(self):
        return self.text[:70]


class WordCollection(Validated):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100, unique=True)
    position = models.PositiveIntegerField(unique=True)

    class Meta:
        ordering = ["position"]

    def __str__(self):
        return self.name


class VocabularyEntry(Validated):
    level = models.ForeignKey(CEFRLevel, on_delete=models.PROTECT)
    term = models.CharField(max_length=150, db_index=True)
    part_of_speech = models.CharField(max_length=40)
    definition = models.TextField()
    example = models.TextField(blank=True)
    pronunciation = models.CharField(max_length=180, blank=True)
    ipa = models.CharField(max_length=180, blank=True)
    synonyms = models.CharField(max_length=250, blank=True)
    antonyms = models.CharField(max_length=250, blank=True)
    usage = models.TextField(blank=True)
    second_example = models.TextField(blank=True)
    related_forms = models.TextField(blank=True)
    collocations = models.TextField(blank=True)
    mistake = models.TextField(blank=True)
    collections = models.ManyToManyField(WordCollection, related_name="entries", blank=True)
    lessons = models.ManyToManyField(Lesson, related_name="vocabulary", blank=True)

    class Meta:
        indexes = [models.Index(fields=["level", "term"])]
        constraints = [models.UniqueConstraint(
            models.functions.Lower(models.functions.Trim("term")), name="unique_word_term")]

    def clean(self):
        self.term = " ".join(self.term.split())
        super().clean()

    def __str__(self):
        return self.term
