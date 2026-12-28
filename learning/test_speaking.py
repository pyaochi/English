from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import SpeakingLesson, SpeakingSession
from .speaking import compare


class SpeakingTests(TestCase):
    def send(self, path, text, turn=0, mode="local"):
        return self.client.post(path, {"text": text, "turn": turn, "mode": mode}, follow=True)

    def test_bank_and_filters(self):
        lessons = SpeakingLesson.objects.all()
        self.assertEqual(len(lessons), 18)
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            self.assertEqual(len(self.client.get("/speaking/", {"level": level}).context["lessons"]), 3)
        self.assertEqual(len(self.client.get("/speaking/?q=phonics").context["lessons"]), 1)
        self.assertEqual(self.client.get("/speaking/lessons/").status_code, 200)
        self.assertEqual(len(lessons.get(slug="alphabet").examples), 26)
        for lesson in lessons:
            self.assertEqual(len(lesson.prompts), 3)
            for row in lesson.prompts:
                self.assertTrue(all(row[k] for k in ("question", "model", "tip")))
            self.assertContains(self.client.get(f"/speaking/{lesson.slug}/"), 'id="record"')

    def test_guest_conversation_and_registration(self):
        first = self.send("/speaking/everyday/", "I want a coffee")
        self.assertContains(first, "One coffee, then.")
        self.assertContains(first, "I’d like a coffee")
        url = first.redirect_chain[-1][0]
        self.assertEqual(self.send(url, "Replay", 0).status_code, 400)
        self.send(url, "Take away, please", 1)
        self.assertContains(self.send(url, "Can I pay by card?", 2), "Session complete")
        self.assertEqual(self.send(url, "Again", 3).status_code, 400)
        self.assertEqual(len(self.client.get("/speaking/").context["completed"]), 1)
        password = "Speech-test-example-84!"
        self.assertRedirects(self.client.post("/register/", {
            "username": "learner", "password1": password, "password2": password}), "/")
        self.assertEqual(len(SpeakingSession.objects.get().turns), 3)
        self.assertContains(self.client.get(url), "I want a coffee")
        self.assertNotIn("speaking", self.client.session)
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertFalse(self.client.get("/speaking/").context["completed"])

    def test_owned_session_and_validation(self):
        self.client.force_login(get_user_model().objects.create_user("speaker"))
        url = "/speaking/introductions/"
        for invalid in ("", "...", "a" * 2001):
            self.assertEqual(self.send(url, invalid).status_code, 400)
        self.assertEqual(self.send(url, "Hi", mode="unknown").status_code, 400)
        start = self.send(url, "I am Lee")
        session = start.redirect_chain[-1][0]
        result = self.send(session, "she go to school", 1)
        self.assertContains(result, "she goes to school")
        self.assertContains(result, "Go and do take")
        self.assertEqual(len(SpeakingSession.objects.get().turns), 2)
        self.assertEqual(self.client.get(session.replace("introductions", "opinions")).status_code, 404)

    def test_transcript_comparison(self):
        self.assertIn("matches", compare("K, I, M.", "Kim", True))
        self.assertIn("Missing", compare("I ordered tea.", "I ordered", False))
        self.assertIn("Extra", compare("Hello", "Hello there", False))
        answer = self.send("/speaking/vowels/", "ship ship sit seat")
        self.assertContains(answer, "Target: “sheep”")
        self.assertNotContains(answer, "pronunciation score")

    @override_settings(SPEAKING_AI_KEY="test-only")
    @patch("learning.speaking.tutor_response")
    def test_optional_ai_and_fallback(self, ai):
        path = "/speaking/interview/"
        self.assertEqual(self.send(path, "hello", mode="ai").status_code, 400)
        user = get_user_model().objects.create_user("candidate")
        self.client.force_login(user)
        key = f"speaking-ai-{user.pk}"
        cache.delete(key)
        self.addCleanup(cache.delete, key)
        self.assertEqual(self.send("/speaking/phonics/", "cat", mode="ai").status_code, 400)
        ai.assert_not_called()
        ai.return_value = dict(feedback="Try a specific example.", grammar="Check agreement.",
                               revision="I manage a team.", natural="I lead a team.",
                               next="How did your team handle the delay?")
        result = self.send(path, "I manages a team", mode="ai")
        self.assertContains(result, "How did your team handle the delay?")
        self.assertContains(result, "I lead a team.")
        url = result.redirect_chain[-1][0]
        cache.delete(key)
        ai.return_value = {"bad": True}
        self.assertContains(self.send(url, "We met weekly.", 1, "ai"), "AI review unavailable")
        self.assertEqual(ai.call_args.args[-1]["history"][0][1], "I manages a team")
        self.send(url, "I agree.", 2)
        self.assertEqual(ai.call_count, 2)
