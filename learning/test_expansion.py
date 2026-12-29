from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from django.utils.html import escape

from .expansion import load, records
from .models import (ExamResult, LessonProgress, StudySet, VocabularyEntry,
                     WordState, XPEvent)
from .vocabulary import schedule


class ExpansionTests(TestCase):
    def test_reading_checkpoint_keeps_source_available(self):
        load("course","A1")
        for key in ("cinema","recycling"):
            unit = StudySet.objects.get(lesson__key="plus-a1-"+key)
            page = self.client.get(f"/workshop/{unit.lesson.key}/?section=test")
            self.assertContains(page,unit.notes["reference"])
            self.assertNotContains(page,unit.notes["summary"])
            self.assertNotContains(page,unit.test.items.first().question.explanation)

    def test_trend_boundaries_and_missing_evidence(self):
        from .insights import comparison
        today = timezone.localdate()
        evidence = [(today-timedelta(days=age),score) for age,score in
                    ((-1,100),(0,100),(6,50),(7,0),(13,50),(14,100))]
        self.assertEqual(comparison(evidence,today,7), {
            "count":2,"prior_count":2,"current":"75%","previous":"25%","change":"+50.0 pp"})
        self.assertIsNone(comparison(evidence,today,1)["change"])

    def test_private_practice_metrics(self):
        from uuid import uuid4
        from .models import WordAttempt, WritingTask, WritingEntry, SpeakingLesson, SpeakingSession
        learner = get_user_model().objects.create_user("metrics")
        now = timezone.now()
        self.client.force_login(learner)
        for mode,score in (("cards",0),("review",0),("quiz",4)):
            WordAttempt.objects.create(user=learner,token=uuid4(),mode=mode,score=score,total=5)
        WordState.objects.create(user=learner,word=VocabularyEntry.objects.first(),
                                 due=timezone.localdate(),stage=5)
        task = WritingTask.objects.first()
        for errors in (9,2):
            WritingEntry.objects.create(user=learner,task=task,created=now,body="Practice. "*50,
                                        words=50,feedback={"errors":errors})
        lesson = SpeakingLesson.objects.first()
        SpeakingSession.objects.create(user=learner,lesson=lesson,turns=[{"text":"Yes."} for _ in lesson.prompts])
        response = self.client.get("/insights/")
        self.assertEqual(response.context["vocab_trend"]["current"],"80%")
        self.assertEqual(response.context["flag_rate"],4)
        self.assertEqual(response.context["finished_sessions"],1)
        self.assertEqual(response.context["established"],1)
        self.assertEqual(response.context["due"],1)
        self.client.force_login(get_user_model().objects.create_user("separate-metrics"))
        other = self.client.get("/insights/")
        for field in ("due","established","finished_sessions","turns","rated_tasks"):
            self.assertEqual(other.context[field],0)
        self.assertIsNone(other.context["flag_rate"])
        self.assertEqual(other.context["vocab_trend"]["count"],0)

    def test_duplicate_passage_across_levels_and_skills(self):
        load("reading","A1")
        listening = records("listening","B2")[0]
        listening["text"] = "  ".join(records("reading","A1")[0]["text"].upper().split())
        with patch("learning.expansion.records",return_value=[listening]):
            with self.assertRaisesRegex(ValueError,"Duplicate or empty passage"):
                load("listening","B2")
        self.assertFalse(StudySet.objects.filter(series="listening").exists())

    def test_guide_supplements_preserve_questions(self):
        from .models import GrammarGuide
        from .models.curriculum import LEVELS
        before = list(GrammarGuide.objects.order_by("pk").values_list("lesson_id","quiz_id","assessment_id"))
        for level in LEVELS:
            count, changes = load("guides", level, dry=True)
            self.assertGreater(changes, 0)
            self.assertEqual(load("guides", level), (count, changes))
            self.assertEqual(load("guides", level), (count, 0))
        self.assertEqual(before, list(GrammarGuide.objects.order_by("pk").values_list(
            "lesson_id","quiz_id","assessment_id")))
        guide = GrammarGuide.objects.get(lesson__key="grammar-scope")
        page = self.client.get("/grammar/grammar-scope/")
        for text in (guide.independent, guide.solution, guide.summary):
            self.assertContains(page, text)

    def test_advanced_word_collections_and_workshops(self):
        for level, key in (("C1","pilot-decision"), ("C2","hostile-praise")):
            load("course",level)
            url = f"/workshop/plus-{key}/"
            self.assertNotContains(self.client.get(url), "Study flashcards")
            load("words",level)
            page = self.client.get(url)
            slug = page.context["collection"].slug
            self.assertContains(page, f"/vocabulary/play/cards/?collection={slug}")
            quiz = self.client.get(f"/vocabulary/play/quiz/?collection={slug}", follow=True)
            self.assertTrue(quiz.context["items"])
            for item in quiz.context["items"]:
                self.assertTrue(item["word"].collections.filter(slug=slug).exists())
            self.assertNotContains(self.client.get(url+"?section=test"), "Study flashcards")

    def test_productive_skills(self):
        from .models import SpeakingLesson, WritingTask
        from .models.curriculum import LEVELS
        from .writing_feedback import AREAS
        for level in LEVELS:
            for series in ("writing","speaking"):
                count = len(records(series,level))
                self.assertGreater(count,0)
                self.assertEqual(load(series,level), (count,count))
                self.assertEqual(load(series,level), (count,0))
        for task in WritingTask.objects.filter(slug__startswith="plus-"):
            url = f"/writing/{task.slug}/"
            self.assertContains(self.client.get(url), escape(task.analysis))
            page = self.client.post(url, {"action":"review","body":task.sample},follow=True)
            self.assertEqual(set(page.context["report"]["areas"]),set(AREAS))
            self.assertEqual(page.context["report"]["changes"],[])
        prompts = set()
        for level in LEVELS:
            self.assertEqual(SpeakingLesson.objects.filter(level_id=level).count(), 50)
        for lesson in SpeakingLesson.objects.filter(slug__startswith="plus-"):
            self.assertEqual(len(lesson.prompts), 3)
            self.assertGreaterEqual(len(lesson.examples), 3)
            url = f"/speaking/{lesson.slug}/"
            for i, prompt in enumerate(lesson.prompts):
                self.assertNotIn(prompt["question"], prompts)
                prompts.add(prompt["question"])
                response = self.client.post(url, {"turn":i, "text":prompt["model"], "mode":"local"}, follow=True)
                url = response.redirect_chain[-1][0]
            self.assertContains(response,"Session complete")

    def test_archive_evidence_and_private_insights(self):
        from .models import StudyMinute
        from .models.curriculum import LEVELS
        for series in ("reading", "listening", "ielts"):
            for level in LEVELS:
                load(series, level)
        self.assertEqual(self.client.get("/insights/").status_code, 302)
        self.assertEqual(self.client.post("/insights/minute/").status_code, 403)
        self.client.force_login(get_user_model().objects.create_user("reader"))
        now = timezone.now()
        with patch("learning.insights.timezone.now", return_value=now):
            for _ in range(2):
                self.assertEqual(self.client.post("/insights/minute/").status_code, 204)
        self.assertEqual(StudyMinute.objects.count(), 1)
        for unit in StudySet.objects.exclude(series="course"):
            url = f"/workshop/{unit.lesson.key}/"
            self.assertContains(self.client.get(url), escape(unit.lesson.title))
            items = list(unit.test.items.all())
            data = {str(i.pk): i.question.answers.get(correct=True).pk for i in items}
            data[str(items[0].pk)] = items[0].question.answers.filter(correct=False).first().pk
            response = self.client.post(url, data)
            self.assertContains(response, escape(items[0].question.explanation))
            self.assertContains(self.client.get(f"/workshops/{unit.series}/"), "Try again")
        self.assertFalse(XPEvent.objects.exists())
        response = self.client.get("/insights/")
        self.assertContains(response, "Missed answers:")
        self.assertEqual(response.context["total"], StudySet.objects.exclude(series="course").count())
        self.client.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(self.client.get("/insights/").context["total"], 0)

    def test_grammar_formats(self):
        from .examcenter import choose_questions, grade_objective, snapshot_for
        from .models import ExamBankQuestion, ExamPaper
        from .models.curriculum import LEVELS
        for level in LEVELS:
            count,created = load("grammar", level)
            self.assertGreaterEqual(count,9)
            self.assertEqual(count,created)
            self.assertEqual(load("grammar", level), (count, 0))
        paper = ExamPaper.objects.get(category__key="grammar", size=10)
        self.assertEqual(len({item["format"] for item in choose_questions(paper)}), 10)
        for row in ExamBankQuestion.objects.filter(source__startswith="grammar-pack:"):
            snap = snapshot_for(row, 1, "qa")
            answer = row.choices.index(row.answer[0]) if row.input=="choice" else row.answer[0]
            payload = {"q1":answer} if row.input!="match" else {
                f"q1p{i}":snap["choices"].index(v) for i,v in enumerate(row.answer)}
            self.assertTrue(grade_objective(snap, payload, 1)["is_correct"])
            self.assertFalse(grade_objective(snap, {}, 1)["is_correct"])

    def test_atomic_words(self):
        rows = records("words", "A1")
        count = len(rows)
        before = VocabularyEntry.objects.count()
        self.assertEqual(load("words", "A1", dry=True), (count, count))
        self.assertEqual(VocabularyEntry.objects.count(), before)
        self.assertEqual(load("words", "A1"), (count, count))
        self.assertEqual(load("words", "A1"), (count, 0))
        self.assertEqual(VocabularyEntry.objects.count(), before + count)
        with patch("learning.expansion.records", return_value=rows + rows[:1]):
            with self.assertRaises(ValueError):
                load("words", "A1")
        url = "/vocabulary/?level=A1&q=once+a+week"
        # Search collocations independently of the example text.
        page = self.client.get(url)
        self.assertIn("week", [w.term for w in page.context["words"]])
        self.assertNotContains(self.client.get("/vocabulary/?level=C2&q=once+a+week"), ">week<")
        for word in VocabularyEntry.objects.filter(collections__slug__startswith="plus-"):
            self.assertContains(self.client.get(f"/vocabulary/word/{word.pk}/"), word.mistake)

    def test_recurring_guest_errors_and_transfer(self):
        load("words", "A1")
        for _ in range(2):
            page = self.client.get("/vocabulary/play/spelling/?level=A1&q=once+a+week", follow=True)
            url = page.redirect_chain[-1][0]
            items = page.context["items"]
            self.assertEqual([i["word"].term for i in items], ["week"])
            self.assertNotIn("week", items[0]["clue"])
            for repeat in range(2):
                self.client.post(url, {"q0": "weak"})
        page = self.client.get("/vocabulary/?list=recurring")
        self.assertEqual([w.term for w in page.context["words"]], ["week"])
        password = "Test-words-7824!"
        self.client.post("/register/", {"username": "reader", "password1": password, "password2": password})
        state = WordState.objects.get(word__term="week")
        self.assertEqual((state.attempts, state.mistakes), (2, 2))
        self.client.force_login(get_user_model().objects.create_user("someone"))
        self.assertEqual(self.client.get("/vocabulary/?list=recurring").context["words"].paginator.count, 0)

    def test_delayed_recall(self):
        state = WordState()
        today = timezone.localdate()
        schedule(state, True, today)
        schedule(state, True, today)
        schedule(state, False, today + timedelta(days=1))
        schedule(state, True, today + timedelta(days=1))
        self.assertEqual((state.delayed_reviews, state.lapses), (1, 1))
        schedule(state, True, today + timedelta(days=2))
        self.assertEqual((state.delayed_reviews, state.lapses), (2, 1))

    def test_assessment_threshold_and_replay(self):
        load("course", "A1")
        self.assertEqual(load("course", "A1")[1], 0)
        unit = StudySet.objects.get(lesson__key="plus-one-many")
        url = f"/workshop/{unit.lesson.key}/?section=test"
        self.client.force_login(get_user_model().objects.create_user("learner"))
        items = list(unit.test.items.all())
        self.assertEqual(len(items), 10)
        data = {str(item.pk): item.question.answers.get(correct=i < 7).pk
                for i, item in enumerate(items)}
        self.assertContains(self.client.post(url, data), "7 / 10 correct")
        self.assertFalse(LessonProgress.objects.exists())
        data[str(items[7].pk)] = items[7].question.answers.get(correct=True).pk
        for _ in range(2):
            self.assertContains(self.client.post(url, data), "8 / 10 correct")
        self.assertEqual(XPEvent.objects.count(), 1)
        self.assertEqual(ExamResult.objects.filter(attempt__exam=unit.test).count(), 3)
