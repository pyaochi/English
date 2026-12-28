import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import WritingEntry, WritingTask
from .writing_feedback import AREAS, CHECKS, edit, local_review


class WritingTests(TestCase):
    url = "/writing/sentences/"

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("writer")

    def submit(self, body, action="review"):
        return self.client.post(self.url, {"body": body, "action": action}, follow=True)

    def test_content_and_filters(self):
        tasks = WritingTask.objects.all()
        self.assertEqual(len(tasks), 18)
        self.assertEqual(set(CHECKS), {t.slug for t in tasks})
        for task in tasks:
            self.assertTrue(all([task.lesson, task.prompt, task.template, task.sample, task.vocabulary, task.revision]))
            self.assertContains(self.client.get(f"/writing/{task.slug}/"), task.sample)
            report = local_review(task, task.sample)
            self.assertEqual(set(report["areas"]), set(AREAS))
            self.assertEqual(report["changes"], [], task.slug)
        self.assertEqual(len(self.client.get("/writing/?level=C1").context["tasks"]), 3)
        self.assertContains(self.client.get("/writing/?q=professional"), "Professional emails")
        self.assertEqual(self.client.get("/writing/lessons/").status_code, 200)

    def test_revision_and_progress(self):
        self.client.force_login(self.user)
        draft = self.submit("I eat bread.", "draft")
        self.assertContains(draft, "Draft saved")
        self.assertEqual(self.client.get("/writing/").context["reviewed"], 0)
        first = self.submit("she go to school. i has a apple")
        self.assertContains(first, "She goes to school.")
        self.assertContains(first, "I have an apple.")
        self.assertContains(first, "Include a breakfast drink")
        self.assertContains(first, "Use an before a vowel sound")
        second = self.submit("I eat bread. I drink milk. My sister eats with me.")
        self.assertEqual(second.context["report"]["errors"], 0)
        self.assertEqual(second.context["previous"], first.context["entry"])
        self.assertEqual(self.client.get("/writing/").context["reviewed"], 1)
        self.assertEqual(self.client.get("/writing/").context["count"], 2)
        self.assertEqual(WritingEntry.objects.count(), 3)
        pk = draft.context["entry"].pk
        self.assertEqual(self.client.get(self.url + f"?version={pk}").context["body"], "I eat bread.")
        self.assertEqual(self.client.get(f"/writing/email/?version={pk}").status_code, 404)
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(self.client.get(f"/writing/history/{pk}/").status_code, 404)
        self.assertEqual(self.client.get(self.url + f"?version={pk}").status_code, 404)
        self.assertNotContains(self.client.get("/writing/history/"), "bread")

    def test_guest_transfer_and_validation(self):
        for body in ("", "x" * 12001, "  "):
            self.assertContains(self.submit(body), "Enter some writing")
        self.assertContains(self.submit("I eat [food]."), "Replace the template")
        self.assertEqual(self.submit("Test", "other").status_code, 400)
        self.assertEqual(self.submit("Test", "ai").status_code, 400)
        self.submit("First draft", "draft")
        self.assertContains(self.submit("My breakfast is <script>bad()</script>."), "&lt;script&gt;")
        password = "Morning-Sample-6135!"
        self.assertRedirects(self.client.post("/register/", {
            "username": "mywriting", "password1": password, "password2": password}), "/")
        self.assertEqual(WritingEntry.objects.count(), 2)
        self.assertNotIn("writing_entries", self.client.session)
        self.assertContains(self.client.get("/writing/history/"), "First draft")
        self.assertEqual(self.client.get("/writing/").context["reviewed"], 1)

    def test_questions_and_agreement(self):
        for text in ("Does she work?", "Can he go?", "Do they play?", "I have an hour."):
            self.assertEqual(edit(text)[0], text)
        for text, fixed in [("She don't goes.", "She doesn’t go."), ("He enjoys to read.", "He enjoys reading."),
                            ("They was here.", "They were here."), ("We have went home.", "We have gone home.")]:
            self.assertEqual(edit(text)[0], fixed)

    @override_settings(WRITING_AI_KEY="test-only")
    @patch("learning.writing_feedback.urlopen")
    def test_opt_in_ai_and_fallback(self, send):
        key = f"writing-ai-{self.user.pk}"
        cache.delete(key)
        self.addCleanup(cache.delete, key)
        self.client.force_login(self.user)
        self.submit("I eat toast.")
        send.assert_not_called()
        response = {"areas": {name: "Check examples." for name in AREAS}, "changes": [
            {"before": "Not in submission", "after": "Other", "why": "Other"},
            {"before": "I eat toast.", "after": "I have toast.", "why": "Alternative phrasing."}]}
        send.return_value.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": json.dumps(response)}}]})
        result = self.submit("I eat toast.", "ai")
        self.assertContains(result, "AI-assisted review")
        self.assertContains(result, "Alternative phrasing.")
        self.assertNotContains(result, "Not in submission")
        self.assertContains(self.submit("I eat toast.", "ai"), "limited to one")
        self.assertEqual(send.call_count, 1)
        cache.delete(key)
        send.side_effect = TimeoutError
        self.assertContains(self.submit("I eat toast.", "ai"), "AI feedback was unavailable")
