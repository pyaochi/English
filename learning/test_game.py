from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Answer, DailyActivity, Lesson, LessonProgress, Profile


class ChallengeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("learner")
        self.client.force_login(self.user)
        self.url = "/study/grammar/"
        self.options = Answer.objects.filter(question__exercise__lesson__key="grammar",
                                             question__exercise__title="Quick check", question__position=1)
        self.right = self.options.get(correct=True)
        self.wrong = self.options.filter(correct=False).first()

    def test_hearts_and_recall(self):
        self.client.post("/quests/", {"hearts": "on"})
        self.client.post(self.url, {"answer": "9999999"})
        self.assertEqual(self.client.get("/quests/").context["hearts"], 5)
        for _ in range(5):
            self.client.post(self.url, {"answer": self.wrong.pk})
        self.assertRedirects(self.client.post(self.url, {"answer": self.right.pk}), "/quests/")
        self.assertFalse(LessonProgress.objects.exists())
        self.assertContains(self.client.get("/quests/review/"), self.wrong.text)
        data = {"answer": self.right.pk, "question": self.right.question_id}
        self.client.post("/quests/review/", data)
        self.client.post("/quests/review/", data)
        page = self.client.get("/quests/")
        self.assertEqual(page.context["hearts"], 1)
        self.assertEqual(page.context["xp"], 0)
        self.assertEqual(page.context["due_count"], 0)
        self.client.post(self.url, {"answer": self.right.pk})
        today = timezone.localdate()
        # Days 0, 1 and 4 may all fall in the first Monday–Sunday week.
        weekly = 0
        for number, days in enumerate([1, 4, 11], 1):
            with patch("django.utils.timezone.localdate", return_value=today + timedelta(days=days)):
                page = self.client.get("/quests/")
                self.assertEqual(page.context["hearts"], 5)
                self.assertEqual(page.context["due_count"], 1)
                self.client.post("/quests/review/", data)
                page = self.client.get("/")
                extra = 20 if number == 2 and today.weekday() <= 2 else 0
                weekly += extra
                self.assertEqual(page.context["today_xp"], 3 + extra)
                self.assertEqual(page.context["xp"], 10 + number * 3 + weekly)
        self.assertFalse(Profile.objects.get(user=self.user).game["cards"])

    def test_weekly_and_word_bonus_transfer(self):
        self.client.logout()
        page = self.client.get("/vocabulary/play/daily/", follow=True)
        answers = {i["name"]: i["word"].pk if i["kind"] == "quiz" else i["word"].term
                   for i in page.context["items"]}
        url = page.redirect_chain[-1][0]
        self.client.post(url, answers)
        self.client.post(url, answers)
        self.assertEqual(self.client.get("/").context["xp"], 15)
        self.client.post(self.url, {"answer": self.wrong.pk})
        password = "Practice-Transfer-818!"
        self.client.post("/register/", {"username": "transfer", "password1": password, "password2": password})
        page = self.client.get("/")
        self.assertEqual(page.context["streak"], 1)
        self.assertEqual(page.context["due_count"], 1)
        self.assertEqual(page.context["today_xp"], 15)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/quests/").context["due_count"], 0)
        today = timezone.localdate()
        monday = today - timedelta(days=today.weekday())
        for offset in range(2):
            DailyActivity.objects.create(user=self.user, day=monday + timedelta(days=offset))
        with patch("django.utils.timezone.localdate", return_value=monday + timedelta(days=2)):
            page = self.client.get("/vocabulary/play/daily/", follow=True)
            answers = {i["name"]: i["word"].pk if i["kind"] == "quiz" else i["word"].term
                       for i in page.context["items"]}
            self.client.post(page.redirect_chain[-1][0], answers)
            page = self.client.get("/")
            self.assertEqual(page.context["weekly_count"], 3)
            self.assertEqual(page.context["today_xp"], 35)

    def test_milestone_and_no_click_credit(self):
        lesson = Lesson.objects.get(key="grammar")
        lesson.exercises.filter(title="Quick check").update(title="Unpublished")
        self.assertContains(self.client.post(self.url), "Practice only")
        self.assertFalse(LessonProgress.objects.exists())
        lesson.exercises.filter(title="Unpublished").update(title="Quick check")
        from .progress import complete
        for item in Lesson.objects.filter(published=True).exclude(pk=lesson.pk)[:9]:
            complete(self.user, item)
        self.client.post(self.url, {"answer": self.right.pk})
        self.client.post(self.url, {"answer": self.right.pk})
        page = self.client.get("/")
        self.assertEqual(page.context["rank"], 2)
        self.assertEqual(page.context["xp"], 120)
        self.assertEqual(page.context["rank_progress"], 20)

    def test_listening_miss_is_retrievable(self):
        url = "/listening/day/"
        items = self.client.get(url).context["items"]
        data = {str(i.pk): i.options[0].text if i.typed else next(a.pk for a in i.options if a.correct)
                for i in items}
        data[str(items[0].pk)] = "eight"
        self.client.post(url, data)
        retry = self.client.get("/quests/review/")
        self.assertContains(retry, "/static/listening/day.mp3")
        self.assertContains(retry, "eight")
        self.client.post("/quests/review/", {"answer": "Seven.", "question": items[0].question_id})
        self.assertEqual(self.client.get("/quests/").context["due_count"], 0)
