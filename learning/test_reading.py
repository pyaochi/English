from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import ExamResponse, ExamResult, ReadingPaper
from .reading import FORMATS, SKILLS


class ReadingTests(TestCase):
    def answers(self, url):
        page = self.client.get(url)
        items = page.context["items"]
        return {str(i.pk): (i.options[0].text.upper() + "." if i.typed
                            else str(next(a.pk for a in i.options if a.correct))) for i in items}

    def test_library(self):
        page = self.client.get("/reading/")
        self.assertEqual(page.context["total"], 18)
        self.assertEqual(len(SKILLS), 10)
        self.assertEqual({p.skill for p in page.context["papers"]}, set(SKILLS))
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            group = self.client.get("/reading/", {"level": level}).context["papers"]
            self.assertEqual([p.size for p in group], [3, 6, 10])
            counts = [len(p.passage.split()) for p in group]
            self.assertEqual(counts, sorted(counts))
        filtered = self.client.get("/reading/?q=ledger&length=long")
        self.assertEqual(len(filtered.context["papers"]), 1)
        self.assertContains(filtered, "unanswered letter")
        self.assertEqual(self.client.get("/reading/lessons/").status_code, 200)

    def test_every_paper_and_explanation(self):
        formats = set()
        self.client.force_login(get_user_model().objects.create_user("reader"))
        for paper in ReadingPaper.objects.all():
            url = f"/reading/{paper.slug}/"
            review = self.client.post(url, self.answers(url), follow=True)
            items = review.context["items"]
            self.assertEqual(review.context["score"], len(items))
            for item in items:
                formats.add(item.section)
                self.assertContains(review, item.question.explanation)
                if not item.typed:
                    self.assertEqual(sum(a.correct for a in item.options), 1)
                    for option in item.options:
                        self.assertTrue(option.match_text)
                        self.assertContains(review, option.match_text)
        self.assertEqual(formats, set(FORMATS))
        self.assertEqual(ExamResponse.objects.count(), 114)
        self.assertEqual(self.client.get("/reading/").context["attempted"], 18)
        self.assertEqual(self.client.get("/path/").context["cleared"], "")

    def test_registration_preserves_text_and_isolates_review(self):
        url = "/reading/blue-bag/"
        answers = self.answers(url)
        key = next(k for k, v in answers.items() if v == "BAG.")
        answers[key] = "desk"
        review = self.client.post(url, answers, follow=True)
        self.assertContains(review, "2 / 3 correct")
        self.assertContains(review, "Incorrect · desk")
        self.assertEqual(self.client.get("/reading/picnic/review/1/").status_code, 404)
        password = "Guest-reading-7259!"
        self.client.post("/register/", {"username": "reader", "password1": password, "password2": password})
        result = ExamResult.objects.get()
        self.assertEqual(result.attempt.responses.get(answer=None).text, "desk")
        saved = f"{url}review/{result.pk}/"
        self.assertContains(self.client.get(saved), "2 / 3 correct")
        self.assertEqual(ExamResult.objects.count(), 1)
        self.client.force_login(get_user_model().objects.create_user("someone"))
        self.assertEqual(self.client.get(saved).status_code, 404)
        self.assertEqual(self.client.get("/reading/").context["attempted"], 0)

    def test_validation_and_alternatives(self):
        url = "/reading/cool-route/"
        answers = self.answers(url)
        number = next(k for k, v in answers.items() if v == "FORTY.")
        answers[number] = " 40 "
        for invalid in ("", "a" * 151, ["40", "60"]):
            self.assertContains(self.client.post(url, {**answers, number: invalid}), "one valid response")
        first, second = list(answers)[:2]
        self.assertContains(self.client.post(url, {**answers, first: answers[second]}), "one valid response")
        self.assertNotIn("assessments", self.client.session)
        self.assertContains(self.client.post(url, answers, follow=True), "10 / 10 correct")
