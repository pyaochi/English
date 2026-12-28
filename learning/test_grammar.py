from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import ExamResult, GrammarGuide, LessonProgress, XPEvent


class GrammarTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.guide = GrammarGuide.objects.get(lesson__key="grammar-present-perfect")
        cls.url = "/grammar/grammar-present-perfect/"

    def submit(self, mode, score):
        exam = getattr(self.guide, mode)
        answers = {
            str(item.pk): next(answer.pk for answer in item.question.answers.all()
                               if answer.correct == (item.position <= score))
            for item in exam.items.prefetch_related("question__answers")
        }
        return self.client.post(f"{self.url}{mode}/", answers)

    def test_content(self):
        guides = GrammarGuide.objects.select_related("lesson").prefetch_related(
            "lesson__exercises__questions__answers", "quiz__items", "assessment__items")
        self.assertEqual(len(guides), 45)
        for guide in guides:
            self.assertGreaterEqual(len(guide.lesson.example.split("|")), 2)
            exercises = list(guide.lesson.exercises.all())
            self.assertEqual([len(e.questions.all()) for e in exercises], [2, 3, 10])
            for exercise in exercises:
                for q in exercise.questions.all():
                    self.assertTrue(q.explanation)
                    self.assertEqual(q.prompt.count("___"), 1)
                    self.assertEqual(sum(a.correct for a in q.answers.all()), 1)
            self.assertEqual(len(guide.quiz.items.all()), 3)
            self.assertEqual(len(guide.assessment.items.all()), 10)

    def test_search_and_filter(self):
        response = self.client.get("/grammar/", {"q": "present perfect", "level": "B1", "topic": "Tenses"})
        self.assertContains(response, "Present perfect simple")
        self.assertNotContains(response, "Past perfect continuous")
        self.assertContains(self.client.get("/grammar/?q=unlikelymissingtopic"), "No matching")
        self.assertContains(self.client.get("/grammar/?q=subject-verb+agreement"), "Subject–verb agreement")
        self.assertContains(self.client.get("/grammar/?page=4"), "Page 4 of 4")
        self.assertEqual(self.client.get(self.url + "invalid/").status_code, 404)

    def test_practice_and_completion_guard(self):
        questions = self.guide.lesson.exercises.get(position=1).questions.all()
        choices = {str(q.pk): q.answers.get(correct=True).pk for q in questions}
        response = self.client.post(self.url, choices)
        self.assertContains(response, "Correct!", count=2)
        self.assertContains(self.client.post(self.url + "assessment/", choices), "valid answer")
        self.assertRedirects(self.client.post("/study/grammar-present-perfect/"), self.url)
        self.assertEqual(self.client.get("/").context["xp"], 0)

    def test_guest_conversion(self):
        self.submit("quiz", 3)
        self.submit("quiz", 3)
        self.assertEqual(self.client.get("/").context["xp"], 5)
        self.assertContains(self.submit("assessment", 8), "8 / 10 correct")
        self.assertEqual(self.client.get("/").context["xp"], 15)
        self.assertEqual(self.client.get("/").context["skill_progress"][0]["count"], 1)
        self.assertEqual(self.client.get("/").context["upcoming"], "grammar")
        password = "Grammar-test-retrieval_72!"
        self.client.post("/register/", {"username": "new", "password1": password, "password2": password})
        self.assertEqual(ExamResult.objects.count(), 3)
        self.assertEqual(self.client.get("/").context["xp"], 15)
        self.assertEqual(XPEvent.objects.count(), 1)
        self.assertEqual(self.client.get("/grammar/").context["mastered"], 1)
        self.assertContains(self.client.get(self.url), "Recent attempts")

    def test_scoring_isolation_and_bookmark(self):
        self.client.force_login(get_user_model().objects.create_user("reader"))
        self.submit("assessment", 7)
        self.assertFalse(LessonProgress.objects.exists())
        self.submit("assessment", 8)
        self.submit("assessment", 10)
        self.assertEqual(ExamResult.objects.count(), 3)
        self.assertEqual(XPEvent.objects.count(), 1)
        self.assertEqual(self.client.get("/path/").context["cleared"], "")
        self.client.post("/study/grammar-present-perfect/personal/", {"action": "bookmark"})
        self.assertContains(self.client.get("/library/?saved=1"), "Present perfect simple")
        self.client.force_login(get_user_model().objects.create_user("unrelated"))
        self.assertNotContains(self.client.get(self.url), "Recent attempts")
        self.assertEqual(self.client.get("/grammar/").context["mastered"], 0)
