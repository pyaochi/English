from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import (
    Answer, Conversation, Examination, ExamResult, IELTSAssessment, LearningGoal, Lesson,
)
from .progress import complete


class DashboardTests(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user("one")
        self.client.force_login(self.student)
        self.prefs = {"display_name": "Alex", "native_language": "French", "level": "B1", "target": 20}

    def test_profile_goal_and_recommendation(self):
        self.assertRedirects(self.client.post("/profile/", self.prefs), "/")
        self.assertRedirects(self.client.post("/profile/", {**self.prefs, "target": 30}), "/")
        self.assertEqual(LearningGoal.objects.get().target, 30)
        self.assertEqual(self.client.get("/").context["upcoming"], "grammar")
        complete(self.student, Lesson.objects.get(key="grammar"))
        page = self.client.get("/")
        self.assertContains(page, "Alex")
        self.assertEqual(page.context["goal"], 30)
        self.assertEqual(page.context["current_level"].pk, "B1")
        self.assertEqual(page.context["today_xp"], 10)
        self.assertEqual(page.context["upcoming"], "vocabulary")
        grammar = page.context["skill_progress"][0]
        self.assertEqual(grammar["count"], 1)
        self.assertEqual(grammar["percent"], round(100 / grammar["total"]))

    def test_goal_rollover_and_recent_activity(self):
        yesterday = timezone.now() - timedelta(days=1)
        LearningGoal.objects.create(user=self.student, starts_on=yesterday.date(), ends_on=yesterday.date(),
                                    metric="xp", target=40)
        complete(self.student, Lesson.objects.get(key="grammar"), yesterday)
        page = self.client.get("/")
        self.assertEqual(page.context["xp"], 10)
        self.assertEqual(page.context["today_xp"], 0)
        self.assertEqual(page.context["goal"], 40)
        self.assertEqual(page.context["earned_count"], 1)
        self.assertEqual(page.context["recent"][0]["lesson__key"], "grammar")
        for lesson in Lesson.objects.filter(unit__checkpoint_exam__path_key="a1-1"):
            complete(self.student, lesson)
        page = self.client.get("/")
        self.assertEqual(page.context["earned_count"], 3)
        self.assertEqual(page.context["goal_percent"], 100)
        self.assertEqual(len(page.context["recent"]), 5)

    def test_preferences_validation_and_registration(self):
        self.client.logout()
        invalid = self.client.post("/profile/", {**self.prefs, "target": -1, "level": "C3"})
        self.assertEqual(set(invalid.context["form"].errors), {"target", "level"})
        self.client.post("/profile/", self.prefs)
        answer = Answer.objects.get(question__exercise__lesson__key="grammar",
                                    question__position=1, correct=True)
        self.client.post("/study/grammar/", {"answer": answer.pk})
        self.assertEqual(self.client.get("/").context["today_xp"], 10)
        password = "Test-only-Alex72!"
        self.assertRedirects(self.client.post("/register/", {
            "username": "new", "password1": password, "password2": password,
        }), "/")
        goal = LearningGoal.objects.get()
        self.assertEqual(goal.user.profile.display_name, "Alex")
        self.assertEqual(goal.target, 20)
        self.assertEqual(self.client.get("/").context["today_xp"], 10)

    def test_history_private_and_band_comparison(self):
        exam = Examination.objects.create(title="Personal mock", kind="academic")
        for band in [6, 7]:
            attempt = exam.attempts.create(user=self.student)
            attempt.submitted_at = timezone.now()
            attempt.save()
            result = ExamResult.objects.create(attempt=attempt, score=35, maximum=40)
            IELTSAssessment.objects.create(result=result, listening=band, speaking=band,
                                           reading=band, writing=band)
        chat = Conversation.objects.create(user=self.student, title="Speaking review")
        chat.messages.create(role="user", content="Private message")
        self.assertContains(self.client.get("/"), "Previous overall band: 6.0")
        self.assertContains(self.client.get("/tutor/"), "Private message")
        for path in ("/", "/exams/", "/ielts/"):
            self.assertContains(self.client.get(path), "Personal mock")
        self.client.force_login(get_user_model().objects.create_user("two"))
        for path in ("/", "/exams/", "/ielts/"):
            self.assertNotContains(self.client.get(path), "Personal mock")
        self.assertNotContains(self.client.get("/tutor/"), "Private message")
