from pathlib import Path
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from .ielts import activities, GUIDES, TRACKS, SAMPLES, WORD
from .models import IELTSPractice, IELTSAssessment


class PreparationTests(TestCase):
    def test_catalog_and_workshops(self):
        for track in TRACKS:
            for skill in GUIDES:
                page = self.client.get(reverse("ielts-skill", args=[track, skill]))
                self.assertContains(page, "Independent of IELTS")
                for task in activities(track, skill):
                    url = reverse("ielts-practice", args=[track, skill, task["key"]])
                    self.assertContains(page, url)
                    activity = self.client.get(url)
                    self.assertContains(activity, "Save draft")
                    if task.get("visual"):
                        self.assertContains(activity, "<figure")
                    if task.get("target"):
                        for _, text, _ in SAMPLES.get(task["key"], []):
                            self.assertGreaterEqual(len(WORD.findall(text)), task["target"])
        self.assertEqual(self.client.get("/ielts/general/writing/line/").status_code, 404)
        self.assertEqual(self.client.get("/ielts/academic/writing/formal/").status_code, 404)
        self.assertEqual(self.client.get("/ielts/other/").status_code, 404)

    def test_all_objective_keys_and_audio(self):
        for track, skill in [("academic", "listening"), ("academic", "reading"), ("general", "reading")]:
            url = reverse("ielts-practice", args=[track, skill, skill])
            sections = self.client.get(url).context["sections"]
            data = {}
            for section in sections:
                if skill == "listening":
                    self.assertEqual(len(section["questions"]), 10)
                    self.assertTrue(section.get("script") or section["cues"])
                    path = "willow-field.wav" if section.get("script") else f"listening/{section['track']}.mp3"
                    self.assertGreater((Path("static") / path).stat().st_size, 10000)
                for item in section["questions"]:
                    answer = item["accepted"][0]
                    if item["options"]:
                        self.assertIn(answer, item["options"])
                    elif skill == "reading":
                        self.assertIn(answer.lower(), section["passage"].lower())
                    data[str(item["number"])] = answer.upper()
            self.assertEqual(len(data), 40)
            result = self.client.post(url, data, follow=True)
            self.assertContains(result, "40 / 40 correct")
            self.assertContains(result, "Key:", count=40)
            self.assertContains(self.client.post(url, {"1": "wrong"}, follow=True), "0 / 40 correct")
        self.assertFalse(IELTSAssessment.objects.exists())

    def test_guest_draft_review_and_registration(self):
        path = "/ielts/academic/writing/opinion/"
        draft = self.client.post(path, {"1": "My private outline", "action": "draft"}).url
        self.assertContains(self.client.get(draft), "My private outline")
        self.assertEqual(Client().get(draft).status_code, 404)
        review = self.client.post(draft, {"1": "She have two choices."}).url
        self.assertContains(self.client.get(review), "She has two choices.")
        self.client.post(review, {"1": "replace"})
        self.assertEqual(IELTSPractice.objects.count(), 2)
        self.assertEqual(Client().get(review).status_code, 404)
        password = "Sample-Test-Train-452!"
        self.client.post("/register/", {"username": "testwriter", "password1": password, "password2": password})
        self.assertEqual(IELTSPractice.objects.filter(user__username="testwriter").count(), 2)
        self.assertContains(self.client.get("/ielts/"), review)
        self.client.force_login(get_user_model().objects.create_user("someone"))
        self.assertEqual(self.client.get(review).status_code, 404)

    def test_speaking_and_validation(self):
        path = "/ielts/general/speaking/place/"
        for invalid in (" ", "a" * 12001):
            self.assertContains(self.client.post(path, {"1": invalid}), "Enter at least one answer")
        self.assertFalse(IELTSPractice.objects.exists())
        response = self.client.post(path, {"1": "<script>note</script>"}, follow=True)
        self.assertContains(response, "&lt;script&gt;note")
        self.assertContains(response, "Estimated band 7")
        self.assertContains(response, "Pronunciation")
        self.assertNotContains(self.client.get("/ielts/academic/"), "Resume draft")
        self.assertEqual(Client(enforce_csrf_checks=True).post(path, {"1": "test"}).status_code, 403)
