from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .models import VocabularyEntry, WordAttempt, WordCollection, WordState
from .vocabulary import schedule


class VocabularyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader")
        cls.word = VocabularyEntry.objects.get(term="borrow")
        cls.url = f"/vocabulary/word/{cls.word.pk}/"

    def start(self, mode, filters=""):
        response = self.client.get(f"/vocabulary/play/{mode}/{filters}", follow=True)
        self.assertEqual(response.status_code, 200)
        return response.redirect_chain[-1][0], response.context["items"]

    def correct(self, items):
        answers = {}
        for item in items:
            word, kind = item["word"], item["kind"]
            if kind in ("match", "quiz"):
                value = word.pk
            elif kind in ("cards", "review"):
                value = "known"
            else:
                value = f"  {word.term.upper()}  "
            answers[item["name"]] = value
        return answers

    def test_bank_and_search(self):
        self.assertEqual(WordCollection.objects.count(), 20)
        words = VocabularyEntry.objects.all()
        self.assertEqual(len(words), 120)
        self.assertEqual(len({w.term.strip().casefold() for w in words}), len(words))
        for word in words:
            self.assertIn(word.term, word.example)
            self.assertTrue(all((word.part_of_speech, word.definition, word.ipa, word.pronunciation,
                                 word.second_example, word.synonyms, word.antonyms, word.usage)))
        self.assertEqual(self.client.get("/vocabulary/").context["words"].paginator.count, 120)
        self.assertEqual(self.word.collections.count(), 2)
        response = self.client.get("/vocabulary/?collection=confused&q=borrow")
        self.assertContains(response, "borrow")
        self.assertNotContains(response, "under the weather")
        self.word.pk = None
        self.word.term = " BORROW "
        with self.assertRaises(ValidationError):
            self.word.save()

    def test_all_modes_and_replay(self):
        self.client.force_login(self.user)
        for mode in ("quiz", "cards", "match", "spelling", "challenge", "daily"):
            url, items = self.start(mode)
            self.assertEqual(len(items), 5)
            data = self.correct(items)
            self.assertRedirects(self.client.post(url, data), url)
            self.assertContains(self.client.get(url), "5 / 5")
            self.assertEqual(self.client.get(url).context["run"]["score"], 5)
            self.client.post(url, data)
            self.assertEqual(WordAttempt.objects.filter(mode=mode).count(), 1)
        self.assertRedirects(self.client.get("/vocabulary/play/daily/"), "/vocabulary/")
        self.assertFalse(WordState.objects.filter(stage__gt=1).exists())

    def test_filtered_round_and_misses(self):
        self.client.force_login(self.user)
        self.client.post(self.url, {"action": "favorite"})
        url, items = self.start("spelling", "?list=favorite")
        self.assertEqual([i["word"] for i in items], [self.word])
        self.assertContains(self.client.post(url, {}), "Answer each question")
        self.assertFalse(WordAttempt.objects.exists())
        self.client.post(url, {"q0": "wrong"})
        self.assertEqual(WordAttempt.objects.get().score, 0)
        self.assertEqual(WordState.objects.get().due, timezone.localdate())
        self.assertTrue(WordState.objects.get().difficult)
        review, items = self.start("review")
        self.client.post(review, self.correct(items))
        self.assertEqual(WordState.objects.get().due, timezone.localdate() + timedelta(days=1))
        self.assertEqual(self.client.get("/vocabulary/").context["due"], 0)

    def test_guest_registration_and_privacy(self):
        self.client.post(self.url, {"action": "note", "note": "Private memory tip"})
        self.client.post(self.url, {"action": "difficult"})
        self.client.post(self.url, {"action": "favorite"})
        self.assertContains(self.client.get("/vocabulary/?list=saved"), "Private memory tip")
        daily, items = self.start("daily")
        self.client.post(daily, self.correct(items))
        password = "Guest-word-learning-25!"
        self.assertRedirects(self.client.post("/register/", {
            "username": "member", "password1": password, "password2": password}), "/")
        self.assertEqual(WordState.objects.get(word=self.word).note, "Private memory tip")
        self.assertEqual(WordAttempt.objects.get().score, 5)
        self.assertContains(self.client.get(self.url), "Private memory tip")
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(self.url), "Private memory tip")
        self.assertFalse(self.client.get("/vocabulary/").context["daily"])

    def test_intervals_and_daily_reset(self):
        state = WordState(word=self.word)
        today = timezone.localdate()
        for days in (1, 3, 7, 14, 30, 60, 60):
            schedule(state, True, today)
            self.assertEqual(state.due, today + timedelta(days=days))
            today = state.due
        schedule(state, False, today)
        self.assertEqual(state.stage, 0)
        self.assertTrue(state.difficult)
        url, items = self.start("daily")
        self.client.post(url, self.correct(items))
        with patch("learning.vocabulary.timezone.localdate", return_value=today):
            self.assertIsNone(self.client.get("/vocabulary/").context["daily"])

    def test_invalid_and_duplicate_matches(self):
        self.assertEqual(self.client.get("/vocabulary/play/invalid/").status_code, 404)
        self.assertEqual(self.client.post(self.url, {"action": "unknown"}).status_code, 400)
        url, items = self.start("match")
        self.assertContains(self.client.post(url, {
            item["name"]: items[0]["word"].pk for item in items}), "Answer each question")
        self.assertFalse(self.client.session.get("word_attempts"))
