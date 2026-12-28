from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase

from .listening import ACCENTS, FORMATS
from .models import ExamResponse, ExamResult, ListeningTrack


class ListeningTests(TestCase):
    def answers(self, items):
        return {str(item.pk): (item.options[0].text.upper() + "." if item.typed else
                               str(next(a.pk for a in item.options if a.correct))) for item in items}

    def test_library_and_audio(self):
        page = self.client.get("/listening/")
        self.assertEqual(page.context["total"], 18)
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            self.assertEqual(len(self.client.get("/listening/", {"level": level}).context["tracks"]), 3)
        for accent in ACCENTS:
            tracks = self.client.get("/listening/", {"accent": accent}).context["tracks"]
            self.assertTrue(tracks)
            self.assertTrue(all(accent in t.accents for t in tracks))
        for track in page.context["tracks"]:
            audio = Path(settings.BASE_DIR, "static", "listening", track.slug + ".mp3")
            self.assertAlmostEqual(audio.stat().st_size / 8000, track.seconds, delta=1)
            starts = [cue["start"] for cue in track.cues]
            self.assertEqual(starts[0], 0)
            self.assertEqual(starts, sorted(set(starts)))
            self.assertLess(starts[-1], track.seconds)
        self.assertContains(self.client.get("/listening/?q=interview"), "My first morning shift")
        self.assertEqual(self.client.get("/listening/lessons/").status_code, 200)

    def test_all_tracks_feedback_and_replay(self):
        self.client.force_login(get_user_model().objects.create_user("listener"))
        formats = set()
        for track in ListeningTrack.objects.all():
            url = f"/listening/{track.slug}/"
            page = self.client.get(url)
            items = page.context["items"]
            self.assertEqual(len(items), 5)
            self.assertNotContains(page, "Replay evidence")
            response = self.client.post(url, self.answers(items), follow=True)
            self.assertContains(response, "5 / 5 correct")
            self.assertContains(response, "Replay evidence", count=5)
            for item in items:
                self.assertIn(float(item.start), [cue["start"] for cue in track.cues])
                self.assertContains(response, item.question.explanation)
                formats.add(item.section)
        self.assertEqual(formats, set(FORMATS))
        self.assertEqual(ExamResponse.objects.count(), 90)
        self.assertEqual(self.client.get("/listening/").context["attempted"], 18)
        self.assertEqual(self.client.get("/reading/").context["attempted"], 0)
        self.assertEqual(self.client.get("/path/").context["cleared"], "")

    def test_guest_validation_registration_and_isolation(self):
        url = "/listening/ticket/"
        items = self.client.get(url).context["items"]
        data = self.answers(items)
        self.assertContains(self.client.post(url, {**data, str(items[1].pk): data[str(items[2].pk)]}),
                            "one valid answer")
        self.assertNotIn("assessments", self.client.session)
        data[str(items[-1].pk)] = "10:00"
        data[str(items[-2].pk)] = "library"
        review = self.client.post(url, data, follow=True)
        self.assertContains(review, "4 / 5 correct")
        self.assertContains(review, "Incorrect · library")
        self.assertEqual(self.client.get("/listening/day/review/1/").status_code, 404)
        self.assertEqual(self.client.get("/reading/blue-bag/review/1/").status_code, 404)
        password = "Practice-listen-701!"
        self.client.post("/register/", {"username": "music", "password1": password, "password2": password})
        result = ExamResult.objects.get()
        saved = f"{url}review/{result.pk}/"
        self.assertContains(self.client.get(saved), "Incorrect · library")
        self.assertEqual(result.attempt.responses.filter(answer=None).count(), 2)
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(self.client.get(saved).status_code, 404)
