from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models.deletion import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from . import models as db
from .progress import complete


class ArchitectureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("student")
        cls.lesson = db.Lesson.objects.get(key="grammar")
        cls.exercise = db.Exercise.objects.create(
            title="Introduce yourself", instructions="Choose the correct verb.", lesson=cls.lesson, position=2)
        cls.question = db.Question.objects.create(
            prompt="I __ Sam.", kind="choice", exercise=cls.exercise)
        cls.answer = db.Answer.objects.create(question=cls.question, text="am", correct=True)

    def test_curriculum_and_vocabulary_crud(self):
        self.assertEqual(list(db.CEFRLevel.objects.values_list("pk", flat=True)),
                         ["A1", "A2", "B1", "B2", "C1", "C2"])
        course = db.Course.objects.create(level_id="B2", title="English at work", slug="work", position=3)
        module = db.Module.objects.create(course=course, title="Meetings")
        unit = db.Unit.objects.create(module=module, title="Introductions")
        lesson = db.Lesson.objects.create(
            unit=unit, title="Opening a meeting", key="opening", skill="speaking",
            concept="Greet attendees.", example="Welcome, everyone.", task="Greet a group.")
        self.assertEqual(self.client.get("/study/opening/").status_code, 404)
        lesson.published = True
        lesson.save()
        self.assertContains(self.client.get("/speaking/"), lesson.title)
        term = db.VocabularyEntry.objects.create(
            term="welcome", part_of_speech="verb", definition="Greet someone", level_id="B2")
        term.lessons.add(lesson, self.lesson)
        self.assertEqual(term.lessons.count(), 2)
        self.assertEqual(lesson.vocabulary.get().term, "welcome")
        course.delete()
        self.assertFalse(db.Lesson.objects.filter(key="opening").exists())
        self.assertEqual(term.lessons.get(), self.lesson)
        term.delete()

    def test_uniqueness_and_validation(self):
        with self.assertRaises(ValidationError):
            db.Answer.objects.create(question=self.question, text="are", position=1)
        with self.assertRaises(ValidationError):
            db.Question.objects.create(exercise=self.exercise, kind="invalid", prompt="?", position=2)
        with self.assertRaises(IntegrityError), transaction.atomic():
            db.Answer.objects.filter(pk=self.answer.pk).update(position=0)
        with self.assertRaises(ValidationError):
            db.Question.objects.create(exercise_id=999999, prompt="?", kind="choice")
        with self.assertRaises(ValidationError):
            db.LessonProgress.objects.create(user=self.user, lesson=self.lesson,
                                             completed_at=timezone.now() - timedelta(days=1))

    def test_private_notes_and_bookmarks(self):
        url = "/study/grammar/personal/"
        self.assertEqual(self.client.post(url, {"action": "bookmark"}).status_code, 302)
        self.assertFalse(db.Bookmark.objects.exists())
        self.client.force_login(self.user)
        for action in ["bookmark", "bookmark", "save"]:
            self.assertRedirects(self.client.post(url, {"action": action, "body": "Private example"}),
                                 "/study/grammar/")
        self.assertContains(self.client.get("/library/?saved=1"), self.lesson.title)
        self.client.post(url, {"action": "save", "body": "My new example"})
        self.client.post(url, {"action": "save", "body": " "})
        self.assertEqual(db.PersonalNote.objects.get().body, "My new example")
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertNotContains(self.client.get("/study/grammar/"), "My new example")
        self.assertNotContains(self.client.get("/library/?saved=1"), self.lesson.title)
        for user in (None, self.user):
            if user:
                self.client.force_login(user)
            for action in ("delete", "unbookmark"):
                self.client.post(url, {"action": action, "user": self.user.pk})
            self.assertEqual(db.PersonalNote.objects.exists(), user is None)
            self.assertEqual(db.Bookmark.objects.exists(), user is None)

    def test_profile_goals_and_conversations(self):
        profile = self.user.profile
        profile.level_id = "B1"
        profile.save()
        self.assertEqual(db.Profile.objects.get(user=self.user).level_id, "B1")
        today = timezone.localdate()
        goal = db.LearningGoal.objects.create(user=self.user, target=20, metric="xp", ends_on=today)
        goal.ends_on -= timedelta(days=1)
        with self.assertRaises(ValidationError):
            goal.save()
        chat = db.Conversation.objects.create(user=self.user, title="Grammar", lesson=self.lesson)
        chat.messages.create(role="user", content="What is a noun?")
        chat.messages.create(role="assistant", content="A word naming a person, place or thing.")
        self.assertEqual(list(chat.messages.values_list("role", flat=True)), ["user", "assistant"])
        self.user.delete()
        for model in (db.TutorMessage, db.Conversation, db.Profile, db.LearningGoal):
            self.assertFalse(model.objects.exists())
        self.assertTrue(db.Lesson.objects.filter(pk=self.lesson.pk).exists())

    def test_awards_atomic_and_idempotent(self):
        progress = db.LessonProgress.objects.create(user=self.user, lesson=self.lesson, checkpoint=2)
        with self.assertRaises(ValidationError):
            db.XPEvent.objects.create(progress=progress, points=10)
        with patch.object(db.XPEvent.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                complete(self.user, self.lesson)
        progress.refresh_from_db()
        self.assertIsNone(progress.completed_at)
        self.assertTrue(complete(self.user, self.lesson))
        self.assertFalse(complete(self.user, self.lesson))
        complete(self.user, db.Lesson.objects.get(key="reading"))
        self.assertEqual(db.UserAchievement.objects.get().achievement.code, "first-lesson")
        self.assertEqual(db.XPEvent.objects.count(), 2)
        self.assertEqual(db.DailyActivity.objects.count(), 1)
        with self.assertRaises(ProtectedError):
            self.lesson.delete()

    def test_exam_attempt_responses_and_bands(self):
        exam = db.Examination.objects.create(title="Practice", kind="general", duration_minutes=60)
        item = exam.items.create(question=self.question)
        attempt = exam.attempts.create(user=self.user)
        with self.assertRaises(ValidationError):
            db.ExamResult.objects.create(attempt=attempt, score=1, maximum=1)
        question = db.Question.objects.create(exercise=self.exercise, prompt="Is it true?",
                                              kind="boolean", position=2)
        wrong = question.answers.create(text="Yes")
        with self.assertRaises(ValidationError):
            attempt.responses.create(item=item, answer=wrong)
        quiz = db.Examination.objects.create(title="Quiz", kind="quiz")
        with self.assertRaises(ValidationError):
            attempt.responses.create(item=quiz.items.create(question=question), text="Yes")
        response = attempt.responses.create(item=item, answer=self.answer, points=1)
        attempt.submitted_at = timezone.now()
        attempt.save()
        with self.assertRaises(ValidationError):
            db.ExamResult.objects.create(attempt=attempt, score=2, maximum=1)
        result = db.ExamResult.objects.create(attempt=attempt, score=1, maximum=1)
        bands = db.IELTSAssessment.objects.create(
            result=result, listening=6, reading=7, writing=6, speaking=6)
        self.assertEqual(bands.overall, Decimal("6.5"))
        bands.reading = Decimal("6.2")
        with self.assertRaises(ValidationError):
            bands.save()
        with self.assertRaises(ProtectedError):
            exam.delete()
        attempt.delete()
        self.assertFalse(db.ExamResponse.objects.filter(id=response.pk).exists())
        self.assertFalse(db.IELTSAssessment.objects.exists())

    def test_content_scale_and_bounded_reads(self):
        db.Lesson.objects.bulk_create([
            db.Lesson(unit=self.lesson.unit, position=i, skill="grammar", key=f"test-{i}",
                      title=f"Lesson {i}", concept="Rule", example="Example", task="Practice",
                      published=True) for i in range(7, 307)
        ])
        db.Question.objects.bulk_create([
            db.Question(exercise=self.exercise, position=i, prompt=f"Prompt {i}", kind="choice")
            for i in range(2, 3002)
        ])
        with self.assertNumQueries(2):
            questions = list(self.exercise.questions.prefetch_related("answers")[:20])
            self.assertEqual(questions[0].answers.all()[0], self.answer)
        with self.assertNumQueries(4):
            response = self.client.get("/practice/?page=2")
            self.assertEqual(len(response.context["collection"]), 24)
        self.assertContains(response, "Lesson 25")


class LegacyMigrationTests(TransactionTestCase):
    def test_existing_account_upgrade(self):
        executor = MigrationExecutor(connection)
        old = [("learning", "0001_initial")]
        current = executor.loader.graph.leaf_nodes()
        executor.migrate(old)
        try:
            apps = executor.loader.project_state(old).apps
            user = apps.get_model("auth", "User").objects.create(username="legacy")
            stamp = timezone.now() - timedelta(days=5)
            for key in ("grammar", "writing"):
                apps.get_model("learning", "Completion").objects.create(
                    user_id=user.pk, activity=key, completed_at=stamp)
        finally:
            MigrationExecutor(connection).migrate(current)
        self.assertTrue(db.Profile.objects.filter(user_id=user.pk).exists())
        self.assertEqual(db.LessonProgress.objects.filter(user_id=user.pk, completed_at=stamp).count(), 2)
        self.assertEqual(db.XPEvent.objects.count(), 2)
        self.assertEqual(db.DailyActivity.objects.get().day, stamp.date())
        self.assertEqual(db.UserAchievement.objects.get().earned_at, stamp)
