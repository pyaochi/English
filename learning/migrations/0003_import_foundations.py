"""Frozen Phase 1 catalog and progress import."""
from dataclasses import dataclass

from django.conf import settings
from django.db import migrations


@dataclass(frozen=True)
class Skill:
    key: str
    name: str
    icon: str
    description: str
    title: str
    concept: str
    example: str
    task: str


SKILLS = [
    Skill("grammar", "Grammar", "book-open-text", "Build accurate sentences",
          "Introducing yourself", "Use “am” after “I” and “are” after “you”. In conversation, “I am” often becomes “I’m”.",
          "Hi, I’m Ali. I am a student. Are you a student too?",
          "Say your name using “I’m”. Add a sentence about yourself with “I am”."),
    Skill("vocabulary", "Vocabulary", "layers", "Expand your word bank",
          "Everyday greetings", "Use “Good morning” before noon. Say “Good evening” when meeting someone in the evening. Use “Good night” to say goodbye before bed.",
          "Good morning, Ana! How are you today?",
          "Imagine meeting Ana at 7 pm. Greet her with “Good evening”, then ask how she is."),
    Skill("reading", "Reading", "book-open", "Improve comprehension",
          "A new classmate", "Read the message once for the main idea, then again to find the time and place.",
          "Hello! My name is Lin. I’m new here. I study English in room six every Monday at ten. See you there!",
          "Find the room and day in the message. Check: Lin studies in room six on Mondays."),
    Skill("writing", "Writing", "pen-line", "Express ideas clearly",
          "A friendly message", "Start a short message with a greeting. Give your name and one detail. Capitalize names and the word “I”.",
          "Hello, Ben! I’m Rosa. I live in Lima.",
          "Write a three-sentence message on paper. Check the capital letters and punctuation."),
    Skill("speaking", "Speaking", "mic", "Speak with confidence",
          "Meeting someone", "Speak slowly. Pause after your name, and emphasize “nice” in your greeting.",
          "Hello, I’m Max. Nice to meet you!",
          "Read the greeting aloud twice, then try it from memory with your own name."),
    Skill("listening", "Listening", "headphones", "Train your ear",
          "Listen for a name", "Listen for the speaker’s name and city. Play the message a second time to check.",
          "Hi there! My name is Maya. I live in London. Where do you live?",
          "Say the name and city aloud, then open the transcript to check."),
]


def seed(apps, schema_editor):
    def rows(name):
        return apps.get_model("learning", name).objects.using(schema_editor.connection.alias)

    for code, name in zip(("A1", "A2", "B1", "B2", "C1", "C2"),
                          ("Beginner", "Elementary", "Intermediate", "Upper intermediate",
                           "Advanced", "Proficient")):
        rows("CEFRLevel").get_or_create(code=code, defaults={"name": name})
    course, _ = rows("Course").get_or_create(
        slug="foundations", defaults={"level_id": "A1", "title": "English Foundations"})
    module, _ = rows("Module").get_or_create(
        course_id=course.pk, position=1, defaults={"title": "Getting started"})
    unit, _ = rows("Unit").get_or_create(
        module_id=module.pk, position=1, defaults={"title": "Everyday English"})
    lessons = {
        s.key: rows("Lesson").get_or_create(key=s.key, defaults={
            "skill": s.key, "title": s.title, "unit_id": unit.pk, "position": i,
            "published": True, "concept": s.concept, "example": s.example, "task": s.task,
        })[0]
        for i, s in enumerate(SKILLS, 1)
    }
    first, _ = rows("Achievement").get_or_create(code="first-lesson", defaults={
        "title": "First lesson", "description": "Complete a lesson.", "lessons_required": 1})
    users = apps.get_model(settings.AUTH_USER_MODEL).objects.using(schema_editor.connection.alias)
    for uid in users.values_list("id", flat=True).iterator():
        rows("Profile").get_or_create(user_id=uid)
    for old in rows("Completion").order_by("completed_at").iterator():
        if old.activity not in lessons:
            raise ValueError(f"Unmapped Phase 1 activity: {old.activity}. Map it before migrating.")
        progress, _ = rows("LessonProgress").get_or_create(
            user_id=old.user_id, lesson_id=lessons[old.activity].pk,
            defaults={"started_at": old.completed_at, "completed_at": old.completed_at},
        )
        rows("XPEvent").get_or_create(progress_id=progress.pk, defaults={"points": 10})
        rows("DailyActivity").get_or_create(user_id=old.user_id, day=old.completed_at.date())
        rows("UserAchievement").get_or_create(user_id=old.user_id, achievement_id=first.pk,
                                              defaults={"earned_at": old.completed_at})


def restore(apps, schema_editor):
    alias = schema_editor.connection.alias
    old = apps.get_model("learning", "Completion").objects.using(alias)
    progress = apps.get_model("learning", "LessonProgress").objects.using(alias)
    for row in progress.exclude(completed_at=None).select_related("lesson").iterator():
        old.create(user_id=row.user_id, activity=row.lesson.key, completed_at=row.completed_at)
    # 0002 owns the new tables. Preserve them on a one-step rollback.


class Migration(migrations.Migration):
    dependencies = [("learning", "0002_architecture")]
    operations = [
        migrations.RunPython(seed, restore),
        migrations.DeleteModel(name="Completion"),
    ]
