from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Answer, Examination, ExamResult, Lesson, Unit


class PathwayTests(TestCase):
    def submit(self, key, correct):
        exam = Examination.objects.get(path_key=key)
        items = exam.items.prefetch_related("question__answers")
        choices = {str(item.pk): next(a.pk for a in item.question.answers.all()
                                      if a.correct == (item.position <= correct)) for item in items}
        return self.client.post(f"/assessment/{key}/", choices)

    def test_course_coverage(self):
        self.assertEqual(Unit.objects.filter(checkpoint_exam__isnull=False).count(), 23)
        for level, count in [("A1", 48), ("A2", 18), ("B1", 18), ("B2", 18), ("C1", 18), ("C2", 18)]:
            response = self.client.get(f"/path/?level={level}")
            self.assertEqual(response.context["level"].total, count)
            self.assertEqual(Examination.objects.get(path_key=level.lower()).items.count(), 10)
            for unit in response.context["level"].units:
                self.assertEqual(len(set(l.skill for l in unit.nodes)), 6)
                self.assertEqual(unit.exam.items.count(), 6)
                if level == "A1":
                    self.assertFalse(unit.exam.items.filter(question__position=1).exists())

    def test_locked_direct_requests_and_incorrect_answer(self):
        self.assertEqual(self.client.get("/study/vocabulary/").status_code, 302)
        self.assertEqual(self.client.post("/study/vocabulary/", {"answer": 1}).status_code, 302)
        self.assertEqual(self.submit("a1-1", 6).status_code, 302)
        self.assertContains(self.client.post("/study/grammar/", {"answer": 999999}), "Try again")
        self.assertEqual(self.client.get("/").context["xp"], 0)
        self.assertContains(self.client.post("/assessment/a1/", {}), "Choose one valid answer")
        self.assertNotIn("assessments", self.client.session)

    def test_checkpoint_gate_and_retry(self):
        self.client.force_login(get_user_model().objects.create_user("starter"))
        for lesson in Lesson.objects.filter(unit__checkpoint_exam__path_key="a1-1"):
            solution = Answer.objects.get(question__exercise__lesson=lesson,
                                          question__exercise__title="Quick check",
                                          question__position=1, correct=True)
            self.assertEqual(self.client.post(f"/study/{lesson.key}/", {"answer": solution.pk}).status_code, 302)
        self.assertContains(self.submit("a1-1", 4), "try again")
        self.assertEqual(self.client.get("/study/a1-2-grammar/").status_code, 302)
        self.assertContains(self.submit("a1-1", 5), "Passed")
        self.assertEqual(self.client.get("/").context["upcoming"], "a1-2-grammar")
        self.assertEqual(self.client.get("/study/a1-2-grammar/").status_code, 200)
        self.assertEqual(ExamResult.objects.count(), 2)
        # Six lessons, the daily pair and the first successful checkpoint.
        self.assertEqual(self.client.get("/").context["xp"], 60 + 5 + 20)

    def test_level_exam_due_after_checkpoints(self):
        user = get_user_model().objects.create_user("final")
        self.client.force_login(user)
        from .progress import complete
        for unit in Unit.objects.filter(module__course__level_id="A1", checkpoint_exam__isnull=False).order_by("module__position", "position"):
            for lesson in unit.lessons.all():
                complete(user, lesson)
            self.assertContains(self.submit(unit.checkpoint_exam.path_key, 6), "Passed")
        self.assertEqual(self.client.get("/").context["next_exam"].path_key, "a1")
        self.assertEqual(self.client.get("/study/a2-1-grammar/").status_code, 302)
        self.assertContains(self.submit("a1", 8), "Passed")
        self.assertEqual(self.client.get("/").context["upcoming"], "a2-1-grammar")

    def test_placement_and_registration(self):
        self.assertContains(self.submit("placement", 7), "Recommended starting level: B1")
        self.assertEqual(self.client.get("/").context["upcoming"], "b1-1-grammar")
        self.assertEqual(self.client.get("/study/reading/").status_code, 200)
        password = "CurrentStudyTest_123!"
        self.client.post("/register/", {"username": "placed", "password1": password, "password2": password})
        self.assertEqual(ExamResult.objects.get().cleared_level_id, "A2")
        self.assertEqual(ExamResult.objects.get().attempt.responses.count(), 18)
        self.assertEqual(self.client.get("/").context["upcoming"], "b1-1-grammar")
        self.assertEqual(self.client.get("/").context["xp"], 0)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/").context["upcoming"], "grammar")

    def test_level_challenge_and_no_downgrade(self):
        self.assertContains(self.submit("b2", 7), "try again")
        self.assertEqual(self.client.get("/").context["upcoming"], "grammar")
        self.assertContains(self.submit("b2", 8), "Credit through B2")
        self.submit("a1", 0)
        self.assertEqual(self.client.get("/").context["upcoming"], "c1-1-grammar")
        self.assertEqual(self.client.get("/").context["xp"], 0)
        self.submit("c2", 10)
        self.assertContains(self.client.get("/path/"), "Mastered")
