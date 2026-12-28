"""Cross-feature checks against migrated content and real Django sessions."""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from .examcenter import bank_metas, grade_objective, snapshot_for
from .models import Answer, Conversation, ExamBankQuestion, Lesson, Question
from .test_examcenter import start_run, payload_for


class IntegrationTests(TestCase):
    def test_refresh_logout_and_fresh_login(self):
        password = "Autumn-Walking-9281!"
        self.assertRedirects(self.client.post("/register/", {
            "username": "kim", "password1": password, "password2": password}), "/")
        self.client.post("/profile/", {"display_name": "Kimi", "target": "65"})
        answer = Answer.objects.get(question__exercise__lesson__key="grammar",
                                    question__exercise__title="Quick check", question__position=1, correct=True)
        self.client.post("/study/grammar/", {"answer": answer.pk})
        self.client.post("/study/grammar/personal/", {"action": "save", "body": "Remember agreement"})
        draft = self.client.post("/writing/sentences/", {"action": "draft", "body": "I eat toast."}).url
        speaking = self.client.post("/speaking/everyday/", {"turn": 0, "mode": "local", "text": "A coffee please"}).url
        practice = self.client.post("/ielts/academic/writing/opinion/", {"action": "draft", "1": "Outline example"}).url
        mock = self.client.post("/ielts/general/mock/writing/start/").url
        self.client.post(mock, {"action": "begin", "stage": "writing"})
        self.client.post(mock, {"action": "save", "stage": "writing", "1": "Dear Manager,"})
        pages = {draft: "I eat toast.", speaking: "A coffee please", practice: "Outline example",
                 mock: "Dear Manager,", "/study/grammar/": "Remember agreement"}
        for _ in range(2):
            for url, text in pages.items():
                self.assertContains(self.client.get(url), text)
            for _ in range(2):
                ctx = self.client.get("/").context
                self.assertEqual((ctx["student"], ctx["goal"], ctx["xp"], ctx["streak"], ctx["upcoming"]),
                                 ("Kimi", 65, 10, 1, "vocabulary"))
            self.client.post("/logout/")
            self.assertEqual(self.client.get("/").context["xp"], 0)
            for url in (draft, speaking, practice, mock):
                self.assertEqual(self.client.get(url).status_code, 404)
            self.client = Client()
            self.assertRedirects(self.client.post("/login/", {"username": "kim", "password": password}), "/")

    def test_content_and_every_active_objective_key(self):
        seen = set()
        for lesson in Lesson.objects.filter(published=True):
            parts = tuple(s.strip() for s in (lesson.concept, lesson.example, lesson.task))
            self.assertTrue(all(parts), lesson.key)
            self.assertNotIn(parts, seen)
            seen.add(parts)
        for q in Question.objects.prefetch_related("answers"):
            correct = [a for a in q.answers.all() if a.correct]
            self.assertTrue(correct and all(a.text.strip() for a in correct), q.pk)
            if q.kind in ("choice", "boolean"):
                self.assertEqual(len(correct), 1)
        for row in ExamBankQuestion.objects.filter(active=True).exclude(format="writing").prefetch_related("categories"):
            snap = snapshot_for(row, 1, "integration")
            if row.input == "choice":
                inputs = [{"q1": snap["choices"].index(row.answer[0])}]
            elif row.input == "match":
                inputs = [{f"q1p{i}": snap["choices"].index(v) for i, v in enumerate(row.answer)}]
            else:
                inputs = [{"q1": v} for v in row.answer]
            for data in inputs:
                self.assertTrue(grade_objective(snap, data, 1)["is_correct"], row.source)
            self.assertFalse(grade_objective(snap, {}, 1)["is_correct"], row.source)

    def test_short_long_and_personal_best(self):
        self.client.force_login(get_user_model().objects.create_user("tester"))
        with self.assertNumQueries(1):
            self.assertTrue(bank_metas())
        for size in (100, 5):
            run = start_run(self.client, f"grammar-{size}")
            self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run))
            run.refresh_from_db()
            self.assertEqual(run.score, size)
        for _ in range(8):
            run = start_run(self.client, "grammar-5")
            self.client.post(f"/exam-center/run/{run.token}/submit/")
        self.assertContains(self.client.get("/exam-center/p/grammar-5/"), "Best 100%")
        self.assertContains(self.client.get("/exam-center/"), "Explore 13 exam categories")
        mock = self.client.post("/ielts/academic/mock/reading/start/").url
        self.client.post(mock, {"action": "begin", "stage": "reading"})
        report = self.client.post(mock, {"action": "finish", "stage": "reading"}).url
        self.assertContains(self.client.get("/grammar/grammar-sentence-structure/"), "Choose the correctly written sentence.")
        with CaptureQueriesContext(connection) as queries:
            home = self.client.get("/")
        self.assertLess(len(queries), 40)
        self.assertContains(home, report)
        self.assertContains(home, f"/exam-center/review/{run.token}/")
        self.assertNotContains(Client().get("/"), report)

    def test_recordings_start_at_beginning_and_late_save_cannot_reopen(self):
        run = start_run(self.client, "listening-5")
        url = f"/exam-center/run/{run.token}/"
        page = self.client.get(url)
        self.assertContains(page, "<audio")
        self.assertNotContains(page, "#t=")
        self.client.post(url + "submit/", payload_for(run))
        self.assertTrue(self.client.post(url + "save/", {"answers": {"q1": "0"}},
                                         content_type="application/json").json()["submitted"])
        run.refresh_from_db()
        self.assertEqual((run.draft, run.score), ({}, 5))

    @override_settings(TUTOR_AI_KEY="test-only")
    @patch("learning.views.tutor_response")
    def test_tutor_consent_history_and_failure(self, provider):
        url = "/tutor/ask/"
        data = {"question": "When do I use since?", "consent": "yes"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        user = get_user_model().objects.create_user("learner")
        self.client.force_login(user)
        self.assertContains(self.client.get("/tutor/"), "Ask tutor")
        self.assertEqual(self.client.post(url, {"question": "Hello"}).status_code, 400)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(user)
        self.assertEqual(csrf.post(url, data).status_code, 403)
        provider.assert_not_called()
        key = f"tutor-question:{user.pk}"
        self.addCleanup(cache.delete, key)
        provider.return_value = {"reply": []}
        self.assertContains(self.client.post(url, data, follow=True), "Tutor unavailable")
        self.assertFalse(Conversation.objects.exists())
        cache.delete(key)
        provider.return_value = {"reply": "Try <script>since Monday</script>"}
        self.assertContains(self.client.post(url, data, follow=True), "&lt;script&gt;since Monday")
        self.client.post(url, data)
        self.assertEqual(provider.call_count, 2)
        self.assertEqual(Conversation.objects.get(user=user).messages.count(), 2)
        self.client.force_login(get_user_model().objects.create_user("neighbour"))
        self.assertNotContains(self.client.get("/tutor/"), "since Monday")
