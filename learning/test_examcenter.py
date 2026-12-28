"""Tests for the Examination & Assessment Center."""
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from . import exam_import as blueprint
from .examcenter import (
    choose_questions, expected_answer, grade_objective, grade_writing, normal, percent, recommend,
    snapshot_for,
)
from .models import (
    ExamAttempt, ExamBankQuestion, ExamCategory, ExamPaper, ExamResult, ExamRun,
    ExamRunQuestion, Profile,
)

GOOD_WRITING = """The morning market opens early and fills the square with colour. Local farmers arrange fresh vegetables in neat rows while the smell of bread spreads through the crowd. I can hear a musician playing a gentle song near the entrance, and the sound makes the busy scene feel calm.

Before I leave, I always buy a warm loaf from the bakery on the corner. The baker knows my name and saves the crusty one for me. That small detail turns a simple shopping trip into a welcome routine."""


def payload_for(run, correct=True, skip=()):
    """Build POST data for a run. ``correct=False`` sends blanks."""
    data = {}
    if not correct:
        return data
    for item in run.items.all():
        if item.position in skip:
            continue
        snap = item.snapshot
        fmt, inp = snap["format"], snap["input"]
        if fmt == "writing":
            continue
        if inp == "choice":
            data[f"q{item.position}"] = str(snap["choices"].index(snap["answer"][0]))
        elif inp == "match":
            for number, value in enumerate(snap["answer"]):
                data[f"q{item.position}p{number}"] = str(snap["choices"].index(value))
        else:
            data[f"q{item.position}"] = snap["answer"][0]
    return data


def start_run(client, slug):
    response = client.post(f"/exam-center/p/{slug}/start/")
    assert response.status_code == 302, response.status_code
    token = response["Location"].rstrip("/").split("/")[-1]
    return ExamRun.objects.get(token=token)


class BlueprintTests(TestCase):
    def test_catalog_matches_requirements(self):
        keys = list(ExamCategory.objects.order_by("position").values_list("key", flat=True))
        self.assertEqual(keys, ["grammar", "vocabulary", "reading", "writing", "speaking", "listening",
                                "sentence", "spelling", "mixed", "placement", "module", "level", "mastery"])
        for size in blueprint.SIZES:
            self.assertTrue(ExamPaper.objects.filter(size=size, category__key="grammar").exists())
            self.assertTrue(ExamPaper.objects.filter(size=size, category__key="mixed").exists())
            self.assertTrue(ExamPaper.objects.filter(size=size, category__key="writing").exists())
        self.assertEqual(ExamPaper.objects.count(), 124)
        self.assertEqual(ExamPaper.objects.filter(category__key="module").count(), 0)
        self.assertEqual(ExamPaper.objects.filter(category__key="placement").count(), 4)
        self.assertEqual(ExamPaper.objects.filter(category__key="level").count(), 30)
        self.assertEqual(ExamPaper.objects.filter(category__key="mastery").count(), 18)
        writing15 = ExamPaper.objects.get(slug="writing-15")
        self.assertEqual(writing15.duration_minutes, 35)
        self.assertIsNone(writing15.level_id)
        self.assertEqual(ExamPaper.objects.get(slug="writing-100").duration_minutes, 185)
        self.assertEqual(ExamPaper.objects.get(slug="mixed-100").duration_minutes, 170)
        self.assertEqual(ExamPaper.objects.get(slug="mastery-c2-100").pass_percent, 70)
        self.assertEqual(ExamPaper.objects.get(slug="level-b1-50").level_id, "B1")
        for paper in ExamPaper.objects.select_related("category", "level"):
            paper.full_clean()

    def test_all_blueprints_are_fillable_from_the_bank(self):
        metas = []
        for q in ExamBankQuestion.objects.filter(active=True).prefetch_related("categories"):
            metas.append({"pk": q.pk, "level": q.level_id, "format": q.format,
                          "tags": {c.key for c in q.categories.all()}})
        for paper in ExamPaper.objects.select_related("category"):
            base = [m for m in metas if paper.category.key in m["tags"]]
            caps = (blueprint.level_capacities(base, paper.category.key, paper.level_id)
                    if paper.level_id else None)
            plan = blueprint.buckets(paper.category.key, paper.level_id, paper.size, caps)
            self.assertEqual(sum(b["need"] for b in plan), paper.size, paper.slug)
            chosen, total = set(), 0
            for bucket in plan:
                pool = [m["pk"] for m in base if m["pk"] not in chosen
                        and blueprint.eligible(m, paper.category.key, bucket, paper.level_id)]
                self.assertGreaterEqual(len(pool), bucket["need"], f"{paper.slug} {bucket}")
                chosen.update(pool[:bucket["need"]])
                total += bucket["need"]
            self.assertEqual(total, paper.size)
            self.assertEqual(len(chosen), paper.size)

    def test_bank_quality_and_formats(self):
        active = ExamBankQuestion.objects.filter(active=True)
        self.assertGreaterEqual(active.count(), 1380)
        self.assertEqual(set(active.values_list("format", flat=True)),
                         {"mc", "gap", "tf", "correction", "arrange", "short", "writing", "match",
                          "reading", "listening"})
        for question in active.prefetch_related("categories"):
            question.full_clean()
            self.assertTrue(question.explanation.strip())
            self.assertNotEqual(question.prompt.strip(), "___")
            tags = {c.key for c in question.categories.all()}
            if question.format == "match":
                self.assertGreaterEqual(len(question.parts), 2)
                self.assertEqual(len(question.choices), len(question.parts))
            if question.format == "arrange":
                self.assertGreaterEqual(len(question.choices), 2)
            if question.format == "writing":
                self.assertEqual(question.points, 5)
                self.assertGreaterEqual(question.rubric["min_words"], 1)
            if question.format in ("reading", "tf", "gap"):
                self.assertTrue(question.passage.strip() or "reading" not in tags)
            if "listening" in tags:
                self.assertTrue(question.audio_url.startswith("/static/listening/"))
                self.assertTrue(question.audio_url.endswith(tuple(f"#t={n}" for n in "0123456789."))
                                or "#t=" in question.audio_url)
        self.assertEqual(ExamBankQuestion.objects.filter(active=True, source__startswith="curated:listening").count(), 24)
        self.assertEqual(ExamBankQuestion.objects.filter(active=True, format="match").count(), 12)
        for level in blueprint.LEVEL_CODES:
            self.assertTrue(active.filter(format="match", level_id=level).exists())
            self.assertTrue(active.filter(format="writing", level_id=level).exists())
            self.assertTrue(active.filter(format="correction", level_id=level).exists())
            self.assertTrue(active.filter(format="arrange", level_id=level).exists())

    def test_paper_composition_and_randomised_selection(self):
        metas = [
            {"pk": q.pk, "level": q.level_id, "format": q.format,
             "tags": {c.key for c in q.categories.all()}}
            for q in ExamBankQuestion.objects.filter(active=True).prefetch_related("categories")
        ]
        papers = {p.slug: p for p in ExamPaper.objects.select_related("category")}
        from random import Random

        placement = choose_questions(papers["placement-30"], metas, Random(1))
        self.assertEqual(len(placement), 30)
        counts = {}
        for item in placement:
            counts[item["level"]] = counts.get(item["level"], 0) + 1
            self.assertNotEqual(item["format"], "writing")
        self.assertEqual(counts, {code: 5 for code in blueprint.LEVEL_CODES})

        level = choose_questions(papers["level-b2-30"], metas, Random(2))
        self.assertEqual(len(level), 30)
        self.assertTrue(all(item["level"] == "B2" for item in level))
        self.assertTrue(all(item["format"] != "writing" for item in level))

        mixed = choose_questions(papers["mixed-50"], metas, Random(3))
        self.assertEqual(len(mixed), 50)
        self.assertEqual(sum(item["format"] == "writing" for item in mixed), 2)
        self.assertTrue(all("mixed" in item["tags"] for item in mixed))

        writing = choose_questions(papers["writing-30"], metas, Random(4))
        self.assertEqual(sum(item["format"] == "writing" for item in writing), 2)

        first = {m["pk"] for m in choose_questions(papers["placement-100"], metas, Random(11))}
        second = {m["pk"] for m in choose_questions(papers["placement-100"], metas, Random(12))}
        self.assertEqual(len(first), 100)
        self.assertNotEqual(first, second)

    def test_allocate_respects_weights_and_caps(self):
        result = blueprint.allocate(10, {"a": 70, "b": 20, "c": 10}, {"a": 100, "b": 100, "c": 100})
        self.assertEqual(sum(result.values()), 10)
        self.assertEqual(result, {"a": 7, "b": 2, "c": 1})
        capped = blueprint.allocate(6, {"a": 70, "b": 20, "c": 10}, {"a": 2, "b": 2, "c": 2})
        self.assertEqual(capped, {"a": 2, "b": 2, "c": 2})
        with self.assertRaises(ValueError):
            blueprint.allocate(10, {"a": 70, "b": 20, "c": 10}, {"a": 2, "b": 2, "c": 2})
        with self.assertRaises(ValueError):
            blueprint.allocate(5, {"a": 1}, {"a": 4})

    def test_model_validation(self):
        category = ExamCategory.objects.get(key="level")
        other = ExamCategory.objects.get(key="grammar")
        placement = ExamCategory.objects.get(key="placement")
        with self.assertRaises(ValidationError):
            ExamPaper(category=category, slug="bad-level", title="Bad", size=5, duration_minutes=10,
                      description="x").full_clean()
        with self.assertRaises(ValidationError):
            ExamPaper(category=other, slug="bad-other", title="Bad", size=5, duration_minutes=10,
                      level_id="A1", description="x").full_clean()
        valid = ExamPaper(category=placement, slug="valid-placement-check", title="Valid", size=5,
                          duration_minutes=10, description="x")
        valid.full_clean()
        base = dict(level_id="A1", format="arrange", input="typed", prompt="Arrange.", explanation="Why.",
                    choices=["a", "b"], answer=["a b"], points=1)
        question = ExamBankQuestion(**base)
        question.full_clean()
        with self.assertRaises(ValidationError):
            ExamBankQuestion(**{**base, "choices": []}).full_clean()
        with self.assertRaises(ValidationError):
            ExamBankQuestion(**{**base, "answer": []}).full_clean()
        with self.assertRaises(ValidationError):
            ExamBankQuestion(**{**base, "format": "short", "choices": [], "answer": []}).full_clean()
        with self.assertRaises(ValidationError):
            ExamBankQuestion(level_id="A1", format="writing", input="writing", prompt="Write.",
                             explanation="Why.", rubric={}).full_clean()
        with self.assertRaises(ValidationError):
            ExamBankQuestion(level_id="A1", format="mc", input="typed", prompt="Choose.", explanation="Why.",
                             choices=["a", "b"], answer=["a"]).full_clean()

    def test_management_command_is_idempotent(self):
        before = ExamBankQuestion.objects.filter(active=True).count()
        output = StringIO()
        call_command("import_exam_center", stdout=output)
        self.assertIn("124 papers", output.getvalue())
        self.assertIn("0 created", output.getvalue())
        self.assertEqual(ExamBankQuestion.objects.filter(active=True).count(), before)
        self.assertEqual(ExamPaper.objects.count(), 124)


class GradingTests(SimpleTestCase):
    def test_placement_recommendation_bands(self):
        expected = [(0, "A1"), (29, "A1"), (30, "A2"), (44, "A2"), (45, "B1"), (59, "B1"),
                    (60, "B2"), (74, "B2"), (75, "C1"), (87, "C1"), (88, "C2"), (100, "C2")]
        for value, code in expected:
            self.assertEqual(recommend(value), code, value)

    def test_normalisation_helpers(self):
        self.assertEqual(normal("  She\u2019s   HERE! "), "she's here!")
        self.assertEqual(normal("Hello , world !"), "hello, world!")

    def test_choice_true_false_and_invalid_indices(self):
        snapshot = {"format": "mc", "input": "choice", "choices": ["alpha", "beta"], "answer": ["beta"],
                    "points": 1}
        right = grade_objective(snapshot, {"q1": "1"}, 1)
        self.assertEqual((right["response"], right["is_correct"], right["points"]), ("beta", True, 1))
        wrong = grade_objective(snapshot, {"q1": "0"}, 1)
        self.assertEqual((wrong["response"], wrong["is_correct"], wrong["points"]), ("alpha", False, 0))
        for bad in ("9", "-1", "x", ""):
            graded = grade_objective(snapshot, {"q1": bad}, 1)
            self.assertFalse(graded["is_correct"])
            self.assertEqual(graded["points"], 0)
        tf = {"format": "tf", "input": "choice", "choices": ["True", "False"], "answer": ["False"], "points": 1}
        self.assertTrue(grade_objective(tf, {"q2": "1"}, 2)["is_correct"])
        self.assertFalse(grade_objective(tf, {"q2": "0"}, 2)["is_correct"])

    def test_typed_formats_accept_variants_but_not_nonsense(self):
        gap = {"format": "gap", "input": "typed", "answer": ["colour", "color"], "points": 1}
        self.assertTrue(grade_objective(gap, {"q1": "Colour."}, 1)["is_correct"])
        self.assertTrue(grade_objective(gap, {"q1": "  COLOR "}, 1)["is_correct"])
        self.assertFalse(grade_objective(gap, {"q1": "colours"}, 1)["is_correct"])
        self.assertFalse(grade_objective(gap, {}, 1)["is_correct"])
        short = {"format": "listening", "input": "typed", "answer": ["eight pounds", "8 pounds"], "points": 1}
        self.assertTrue(grade_objective(short, {"q2": "eight pounds"}, 2)["is_correct"])
        self.assertTrue(grade_objective(short, {"q2": "8   POUNDS!"}, 2)["is_correct"])
        self.assertEqual(grade_objective(short, {"q2": "six"}, 2)["details"]["accepted"], ["eight pounds", "8 pounds"])
        self.assertEqual(expected_answer(short), "eight pounds")
        reading = {"format": "reading", "input": "typed", "answer": ["to warn drivers"], "points": 1}
        self.assertTrue(grade_objective(reading, {"q3": "To warn drivers"}, 3)["is_correct"])
        self.assertEqual(expected_answer(reading), "to warn drivers")

    def test_sentence_correction_and_arrangement(self):
        correction = {"format": "correction", "input": "typed", "points": 1,
                      "answer": ["He is married to a doctor.", "He's married to a doctor."]}
        self.assertTrue(grade_objective(correction, {"q1": "he is married to a doctor"}, 1)["is_correct"])
        self.assertTrue(grade_objective(correction, {"q1": "He\u2019s married to a doctor!"}, 1)["is_correct"])
        self.assertFalse(grade_objective(correction, {"q1": "He is married with a doctor."}, 1)["is_correct"])
        arrange = {"format": "arrange", "input": "typed", "points": 1,
                   "answer": ["If you study hard, you will pass the exam."]}
        self.assertTrue(grade_objective(arrange, {"q2": "If you study hard, you will pass the exam."}, 2)["is_correct"])
        self.assertFalse(grade_objective(arrange, {"q2": "If you study hard you will pass the exam."}, 2)["is_correct"])
        self.assertFalse(grade_objective(arrange, {"q2": "you If study hard, will pass the exam."}, 2)["is_correct"])

    def test_matching_is_all_or_nothing_with_per_part_details(self):
        snapshot = {"format": "match", "input": "match", "points": 1,
                    "parts": ["put off", "give up", "look after"],
                    "choices": ["take care of", "postpone", "stop doing something"],
                    "answer": ["postpone", "stop doing something", "take care of"]}
        right = grade_objective(snapshot, {"q1p0": "1", "q1p1": "2", "q1p2": "0"}, 1)
        self.assertTrue(right["is_correct"])
        self.assertEqual(right["points"], 1)
        self.assertEqual([p["correct"] for p in right["details"]["parts"]], [True, True, True])
        one_wrong = grade_objective(snapshot, {"q1p0": "1", "q1p1": "0", "q1p2": "0"}, 1)
        self.assertFalse(one_wrong["is_correct"])
        self.assertEqual(one_wrong["points"], 0)
        self.assertEqual([p["correct"] for p in one_wrong["details"]["parts"]], [True, False, True])
        self.assertEqual(one_wrong["details"]["parts"][0]["label"], "put off")
        self.assertEqual(one_wrong["details"]["parts"][1]["given"], "take care of")
        self.assertEqual(one_wrong["details"]["parts"][1]["expected"], "stop doing something")
        missing = grade_objective(snapshot, {"q1p0": "1"}, 1)
        self.assertFalse(missing["is_correct"])
        self.assertEqual(missing["details"]["parts"][1]["given"], "")
        self.assertEqual(missing["response"], ["postpone", "", ""])

    def test_writing_rubric_uses_transparent_local_criteria(self):
        snapshot = {"format": "writing", "input": "writing", "points": 5, "level": "B2",
                    "rubric": {"min_words": 30, "slug": "market"}}
        with patch("learning.examcenter.local_review",
                   return_value={"errors": 0, "changes": [], "sentences": 5, "paragraphs": 2,
                                 "different": 25, "areas": {"Grammar": "Clean"}}):
            excellent = grade_writing(snapshot, " ".join(f"word{n}" for n in range(35)) + ".")
        self.assertTrue(excellent["is_correct"])
        self.assertEqual(excellent["points"], 5)
        self.assertEqual(excellent["details"]["words"], 35)
        self.assertEqual(len(excellent["details"]["criteria"]), 5)
        self.assertTrue(all(c["met"] for c in excellent["details"]["criteria"]))
        self.assertIn("not a certified", excellent["details"]["label"])
        self.assertIn("provisional", excellent["details"]["label"])
        with patch("learning.examcenter.local_review",
                   return_value={"errors": 3, "changes": [{"before": "a", "after": "b", "why": "c"}],
                                 "sentences": 2, "paragraphs": 1, "different": 5, "areas": {}}):
            weak = grade_writing(snapshot, "Too short.")
        self.assertFalse(weak["is_correct"])
        self.assertEqual(weak["points"], 2)  # organisation and variety pass; 3 criteria fail
        self.assertLess(weak["points"], 4)
        passed = [c["name"] for c in weak["details"]["criteria"] if c["met"]]
        self.assertEqual(passed, ["Organisation", "Vocabulary variety"])
        empty = grade_writing(snapshot, "   ")
        self.assertEqual((empty["points"], empty["is_correct"]), (0, False))
        self.assertEqual(empty["details"]["words"], 0)
        self.assertEqual(empty["details"]["target"], 30)
        self.assertIn("provisional", empty["details"]["label"])

    def test_writing_rubric_with_real_local_feedback(self):
        snapshot = {"format": "writing", "input": "writing", "points": 5, "level": "B2",
                    "rubric": {"min_words": 55, "slug": "market"}}
        graded = grade_writing(snapshot, GOOD_WRITING)
        self.assertTrue(graded["is_correct"])
        self.assertEqual(graded["points"], 5)
        self.assertEqual(graded["details"]["sentences"], 6)
        self.assertEqual(graded["details"]["paragraphs"], 2)
        self.assertGreaterEqual(graded["details"]["words"], 80)
        self.assertIn("areas", graded["details"])


class ExamCenterPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("alice", password="StrongPass123!")
        cls.other = get_user_model().objects.create_user("bob", password="StrongPass123!")

    def test_catalog_paper_and_navigation_pages(self):
        for url in ("/exam-center/", "/exam-center/?category=grammar", "/exam-center/?category=level&level=A1",
                    "/exam-center/?category=mastery&level=C2", "/exam-center/?category=placement",
                    "/exam-center/?category=module", "/exam-center/?category=nonsense&level=Z9"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
        page = self.client.get("/exam-center/")
        self.assertContains(page, "English Examination &amp; Assessment Center")
        self.assertContains(page, str(ExamBankQuestion.objects.filter(active=True).count()))
        self.assertContains(page, "Module assessments")
        for key in ("grammar", "vocabulary", "reading", "writing", "speaking", "listening", "sentence",
                    "spelling", "mixed", "placement", "module", "level", "mastery"):
            self.assertContains(page, f"?category={key}#papers")
        module = self.client.get("/exam-center/?category=module")
        self.assertContains(module, "no practice papers in this category")
        self.assertContains(module, "Open the Learning Path")
        level = self.client.get("/exam-center/?category=level&level=A1")
        self.assertContains(level, "A1 level assessment")
        self.assertContains(level, "Official A1 level examination")
        self.assertContains(level, "/assessment/a1/")
        mastery = self.client.get("/exam-center/?category=mastery&level=C2")
        self.assertContains(mastery, "C2 mastery mock")
        self.assertContains(mastery, "70% to pass")
        self.assertNotContains(mastery, "B1 mastery mock")

        for slug in ("grammar-5", "grammar-100", "writing-15", "mixed-50", "placement-30",
                     "level-a1-20", "mastery-c2-100", "listening-10", "speaking-10"):
            response = self.client.get(f"/exam-center/p/{slug}/")
            self.assertEqual(response.status_code, 200, slug)
            self.assertContains(response, "Start timed exam")
            self.assertContains(response, "Paper blueprint")
        paper = self.client.get("/exam-center/p/writing-15/")
        self.assertContains(paper, "35 minutes")
        self.assertContains(paper, "worth 5 points")
        self.assertContains(paper, "Extended writing task")
        self.assertContains(paper, "18 available")
        placement = self.client.get("/exam-center/p/placement-30/")
        self.assertContains(placement, "Official placement test")
        self.assertContains(placement, "/assessment/placement/")

    def test_existing_exam_history_page_links_to_center(self):
        self.client.force_login(self.user)
        response = self.client.get("/exams/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Open the Examination Center")
        self.assertContains(response, "/exam-center/")

    def test_run_page_renders_all_input_types(self):
        user = self.user
        self.client.force_login(user)
        paper = ExamPaper.objects.get(slug="mixed-15")
        now = timezone.now()
        run = ExamRun.objects.create(user=user, paper=paper, started_at=now, deadline=now + timedelta(minutes=30))
        samples = []
        for fmt in ("mc", "tf", "gap", "listening", "reading", "correction", "arrange", "match", "writing"):
            question = ExamBankQuestion.objects.filter(active=True, format=fmt).first()
            self.assertIsNotNone(question, fmt)
            samples.append(question)
        radios = 0
        for position, question in enumerate(samples, 1):
            snapshot = snapshot_for(question, position, run.token)
            if snapshot["input"] == "choice":
                radios += len(snapshot["choices"])
            ExamRunQuestion.objects.create(run=run, bank_question=question, position=position,
                                           snapshot=snapshot)
        response = self.client.get(f"/exam-center/run/{run.token}/")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(radios, 0)
        self.assertContains(response, 'type="radio"', count=radios)
        self.assertContains(response, 'class="word-bank"')
        self.assertContains(response, "word-chip")
        self.assertContains(response, 'class="writing-input"')
        self.assertContains(response, "local rubric")
        self.assertContains(response, "not a certified band score")
        self.assertContains(response, '<select name="q8p0">', html=False)
        self.assertContains(response, "data-save-url")

    def test_start_requires_post_and_unknown_slug_is_404(self):
        self.assertEqual(self.client.get("/exam-center/p/grammar-5/start/").status_code, 405)
        self.assertEqual(self.client.post("/exam-center/p/no-such-paper/start/").status_code, 404)
        self.assertEqual(self.client.get("/exam-center/p/no-such-paper/").status_code, 404)
        response = self.client.get("/exam-center/run/00000000-0000-0000-0000-000000000000/")
        self.assertEqual(response.status_code, 404)


class ExamRunTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("alice", password="StrongPass123!")
        cls.other = get_user_model().objects.create_user("bob", password="StrongPass123!")

    def test_start_builds_ordered_snapshot_and_new_attempts_differ(self):
        self.client.force_login(self.user)
        before = timezone.now()
        run = start_run(self.client, "mixed-15")
        self.assertEqual(run.user, self.user)
        self.assertEqual(run.items.count(), 15)
        self.assertAlmostEqual((run.deadline - run.started_at).total_seconds(), 35 * 60, delta=2)
        self.assertGreaterEqual(run.started_at, before - timedelta(seconds=2))
        positions = list(run.items.values_list("position", flat=True))
        self.assertEqual(positions, list(range(1, 16)))
        # Writing tasks come last and every item snapshot is complete.
        last = run.items.order_by("position").last().snapshot
        self.assertEqual(last["format"], "writing")
        for item in run.items.all():
            snap = item.snapshot
            self.assertEqual(snap["fingerprint"], item.bank_question.fingerprint)
            if snap["input"] == "choice":
                self.assertIn(snap["answer"][0], snap["choices"])
        second = start_run(self.client, "mixed-15")
        self.assertNotEqual(run.token, second.token)
        self.assertEqual(second.items.count(), 15)

    def test_guest_run_claim_on_login_and_registration(self):
        guest = Client()
        run = start_run(guest, "grammar-5")
        self.assertIsNone(run.user_id)
        self.assertIn(str(run.token), guest.session["exam_runs"])
        self.assertEqual(guest.get(f"/exam-center/run/{run.token}/").status_code, 200)
        response = guest.post("/login/", {"username": "alice", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, 302)
        run.refresh_from_db()
        self.assertEqual(run.user, self.user)
        self.assertContains(guest.get("/exam-center/history/"), "Grammar \u00b7 5 questions")

        second_guest = Client()
        second = start_run(second_guest, "grammar-5")
        response = second_guest.post("/register/", {
            "username": "newstudent", "password1": "Mistral!Passw0rd42",
            "password2": "Mistral!Passw0rd42"})
        self.assertEqual(response.status_code, 302)
        second.refresh_from_db()
        newcomer = get_user_model().objects.get(username="newstudent")
        self.assertEqual(second.user, newcomer)
        self.assertContains(second_guest.get("/exam-center/history/"), "Grammar \u00b7 5 questions")

    def test_autosave_requires_csrf_and_persists_draft(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get("/exam-center/p/grammar-5/")
        token = client.cookies["csrftoken"].value
        self.assertEqual(page.status_code, 200)
        start = client.post("/exam-center/p/grammar-5/start/",
                            {"csrfmiddlewaretoken": token}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(start.status_code, 302)
        run = ExamRun.objects.get(token=start["Location"].rstrip("/").split("/")[-1])
        url = f"/exam-center/run/{run.token}/save/"
        # A randomized matching item uses one key per part, including in position 1.
        key = "q1p0" if run.items.get(position=1).snapshot["input"] == "match" else "q1"
        draft = {key: "0"}
        blocked = client.post(url, data={"answers": draft}, content_type="application/json")
        self.assertEqual(blocked.status_code, 403)
        saved = client.post(url, data={"answers": {**draft, "q99": "ignored", "bad": "x"}},
                            content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(saved.status_code, 200)
        self.assertTrue(saved.json()["saved"])
        run.refresh_from_db()
        self.assertEqual(run.draft, draft)
        too_big = '{"answers": ' + "x" * 300000 + "}"
        self.assertEqual(client.post(url, data=too_big, content_type="application/json",
                                     HTTP_X_CSRFTOKEN=token).status_code, 400)
        self.assertEqual(client.post(url, data="{not json", content_type="application/json",
                                     HTTP_X_CSRFTOKEN=token).status_code, 400)
        self.assertEqual(client.post(url, data='{"answers": []}', content_type="application/json",
                                     HTTP_X_CSRFTOKEN=token).status_code, 400)
        run.refresh_from_db()
        self.assertEqual(run.draft, draft)

    def test_submission_grades_and_is_idempotent(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        # Leave three questions blank: 2 of 5 points is 40%, below the 60% pass mark.
        data = payload_for(run, correct=True, skip=(1, 2, 3))
        response = self.client.post(f"/exam-center/run/{run.token}/submit/", data)
        self.assertRedirects(response, f"/exam-center/review/{run.token}/", fetch_redirect_response=False)
        run.refresh_from_db()
        self.assertEqual(run.reason, "submitted")
        self.assertEqual(run.score, 2)
        self.assertEqual(run.max_score, 5)
        self.assertFalse(run.passed)
        self.assertEqual(run.responses.count(), 5)
        self.assertEqual(run.draft, {})
        first_submit = run.submitted_at
        review = self.client.get(f"/exam-center/review/{run.token}/")
        self.assertEqual(review.status_code, 200)
        self.assertContains(review, "Not passed yet")
        self.assertContains(review, "2 of 5 points")
        self.assertContains(review, "No answer submitted")
        self.assertContains(review, "Why")
        snapshot_explanation = run.items.order_by("position").first().snapshot["explanation"]
        self.assertContains(review, escape(snapshot_explanation))
        # Resubmitting with all correct answers changes nothing.
        again = self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        self.assertEqual(again.status_code, 302)
        run.refresh_from_db()
        self.assertEqual(run.submitted_at, first_submit)
        self.assertEqual(run.score, 2)
        self.assertEqual(self.client.get(f"/exam-center/run/{run.token}/").status_code, 302)
        self.assertTrue(self.client.get(f"/exam-center/run/{run.token}/").url.endswith(
            f"/exam-center/review/{run.token}/"))

    def test_review_page_for_match_and_writing_shows_details(self):
        user = self.user
        self.client.force_login(user)
        paper = ExamPaper.objects.get(slug="mixed-15")
        now = timezone.now()
        run = ExamRun.objects.create(user=user, paper=paper, started_at=now, deadline=now + timedelta(minutes=30))
        chosen = [ExamBankQuestion.objects.get(active=True, source="curated:matching:1"),
                  ExamBankQuestion.objects.filter(active=True, format="writing").first()]
        for position, question in enumerate(chosen, 1):
            ExamRunQuestion.objects.create(run=run, bank_question=question, position=position,
                                           snapshot=snapshot_for(question, position, run.token))
        match, writing = [item.snapshot for item in run.items.order_by("position")]
        data = {
            "q1p0": str(match["choices"].index(match["answer"][0])),
            "q1p1": str(match["choices"].index(match["answer"][1])),
            "q1p2": str(match["choices"].index(match["answer"][2])),
            "q1p3": str((match["choices"].index(match["answer"][3]) + 1) % len(match["choices"])),
            "q2": GOOD_WRITING,
        }
        response = self.client.post(f"/exam-center/run/{run.token}/submit/", data)
        self.assertEqual(response.status_code, 302)
        run.refresh_from_db()
        match_response = run.responses.get(item__position=1)
        self.assertFalse(match_response.is_correct)
        self.assertEqual(match_response.points, 0)
        self.assertEqual([p["correct"] for p in match_response.details["parts"]], [True, True, True, False])
        review = self.client.get(f"/exam-center/review/{run.token}/")
        self.assertContains(review, "Matching questions score only when every part is matched correctly.")
        self.assertContains(review, "Accepted match")
        self.assertContains(review, "Local rubric")
        self.assertContains(review, "provisional practice feedback, not a certified band score")
        self.assertContains(review, "Length target")
        self.assertEqual(run.responses.get(item__position=2).points, 5)

    def test_expired_run_grades_saved_draft_and_ignores_late_answers(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        run.draft = payload_for(run, correct=True, skip=(2, 3, 4, 5))
        run.save()
        past = timezone.now() - timedelta(minutes=20)
        ExamRun.objects.filter(pk=run.pk).update(started_at=past - timedelta(minutes=10), deadline=past)
        late_save = self.client.post(f"/exam-center/run/{run.token}/save/",
                                     data='{"answers": {"q1": "1"}}', content_type="application/json")
        self.assertEqual(late_save.status_code, 200)
        self.assertEqual(late_save.json(), {"saved": False, "expired": True})
        response = self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        self.assertRedirects(response, f"/exam-center/review/{run.token}/", fetch_redirect_response=False)
        run.refresh_from_db()
        self.assertEqual(run.reason, "timeout")
        self.assertEqual(run.score, 1)
        self.assertEqual(run.max_score, 5)
        self.assertEqual(run.submitted_at, past)
        self.assertEqual(run.draft, {})
        late = self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        self.assertEqual(late.status_code, 302)
        run.refresh_from_db()
        self.assertEqual(run.score, 1)

    def test_opening_an_expired_run_finalizes_it(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        past = timezone.now() - timedelta(minutes=1)
        ExamRun.objects.filter(pk=run.pk).update(started_at=past - timedelta(minutes=8), deadline=past)
        response = self.client.get(f"/exam-center/run/{run.token}/")
        self.assertRedirects(response, f"/exam-center/review/{run.token}/", fetch_redirect_response=False)
        run.refresh_from_db()
        self.assertEqual(run.reason, "timeout")
        self.assertEqual(run.score, 0)
        self.assertEqual(run.responses.count(), 5)

    def test_ownership_and_history_isolation(self):
        self.client.force_login(self.user)
        alice_run = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{alice_run.token}/submit/", payload_for(alice_run, correct=True))
        bob = Client()
        bob.force_login(self.other)
        for url in (f"/exam-center/run/{alice_run.token}/", f"/exam-center/review/{alice_run.token}/"):
            self.assertEqual(bob.get(url).status_code, 404)
        self.assertEqual(bob.post(f"/exam-center/run/{alice_run.token}/submit/", {}).status_code, 404)
        self.assertEqual(bob.post(f"/exam-center/run/{alice_run.token}/save/", data="{}",
                                  content_type="application/json").status_code, 404)
        bob_history = bob.get("/exam-center/history/")
        self.assertNotContains(bob_history, "Grammar \u00b7 5 questions")
        self.assertContains(bob_history, "No exam attempts match")
        bob_report = bob.get("/exam-center/report/")
        self.assertNotContains(bob_report, "Grammar \u00b7 5 questions")

        anonymous = Client()
        self.assertEqual(anonymous.get(f"/exam-center/review/{alice_run.token}/").status_code, 404)
        self.assertEqual(anonymous.get(f"/exam-center/run/{alice_run.token}/").status_code, 404)

    def test_guest_runs_are_private_to_the_session(self):
        guest = Client()
        run = start_run(guest, "grammar-5")
        guest.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        self.assertContains(guest.get("/exam-center/history/"), "Grammar \u00b7 5 questions")
        self.assertContains(guest.get("/exam-center/report/"), "Grammar")
        strangel = Client()
        self.assertEqual(strangel.get(f"/exam-center/review/{run.token}/").status_code, 404)
        self.assertNotContains(strangel.get("/exam-center/history/"), "Grammar \u00b7 5 questions")
        self.assertIn("No exam attempts match", strangel.get("/exam-center/history/").content.decode())

    def test_placement_recommendation_and_no_cefr_credit(self):
        self.client.force_login(self.user)
        self.assertEqual(ExamAttempt.objects.count(), 0)
        self.assertEqual(ExamResult.objects.count(), 0)
        run = start_run(self.client, "placement-30")
        self.assertEqual(run.items.count(), 30)
        self.assertEqual(run.items.values_list("snapshot__format", flat=True).distinct().count() > 0, True)
        self.assertFalse(run.items.filter(snapshot__format="writing").exists())
        self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        run.refresh_from_db()
        self.assertEqual(run.score, 30)
        self.assertEqual(run.placement, "C2")
        review = self.client.get(f"/exam-center/review/{run.token}/")
        self.assertContains(review, "Suggested starting level: C2")
        self.assertContains(review, "does not replace the official placement test")
        self.assertContains(review, "/assessment/placement/")

        empty = start_run(self.client, "placement-30")
        self.client.post(f"/exam-center/run/{empty.token}/submit/", {})
        empty.refresh_from_db()
        self.assertEqual((empty.score, empty.passed, empty.placement), (0, False, "A1"))
        self.assertContains(self.client.get(f"/exam-center/review/{empty.token}/"),
                            "Suggested starting level: A1")
        # Center simulations never create official attempts or pathway results.
        self.assertEqual(ExamAttempt.objects.count(), 0)
        self.assertEqual(ExamResult.objects.count(), 0)
        profile = Profile.objects.get(user=self.user)
        self.assertNotIn("passed", profile.game)
        self.assertEqual(profile.game["rewards"].keys() & {"level:C2", "level:C1", "placement"}, set())

    def test_level_mocks_do_not_clear_or_unlock_official_pathway(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "level-a1-20")
        self.assertEqual(set(run.items.values_list("snapshot__level", flat=True)), {"A1"})
        self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        run.refresh_from_db()
        self.assertEqual(run.score, 20)
        self.assertTrue(run.passed)
        review = self.client.get(f"/exam-center/review/{run.token}/")
        self.assertContains(review, "Official A1 level examination")
        self.assertContains(review, "does not unlock units")
        self.assertEqual(ExamAttempt.objects.count(), 0)
        self.assertEqual(ExamResult.objects.count(), 0)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.game.get("rewards").get(f"examcenter:{run.paper_id}")["xp"], 15)
        self.assertNotIn("passed", profile.game)

    def test_first_pass_reward_is_awarded_once_per_paper(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{run.token}/submit/", payload_for(run, correct=True))
        run.refresh_from_db()
        self.assertTrue(run.passed)
        profile = Profile.objects.get(user=self.user)
        key = f"examcenter:{run.paper_id}"
        self.assertEqual(profile.game["rewards"][key]["xp"], 15)
        self.assertEqual(len(profile.game["rewards"]), 1)
        from .progress import summary
        request = self.client.get("/progress/").wsgi_request
        self.assertEqual(summary(request)[1], 15)
        # A second pass of the same paper is recorded but earns no second XP reward.
        retake = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{retake.token}/submit/", payload_for(retake, correct=True))
        profile.refresh_from_db()
        self.assertIn(key, profile.game["rewards"])
        self.assertEqual(len(profile.game["rewards"]), 1)
        # Failing another paper earns no pass reward.
        failed = start_run(self.client, "vocabulary-5")
        self.client.post(f"/exam-center/run/{failed.token}/submit/", {})
        failed.refresh_from_db()
        self.assertFalse(failed.passed)
        profile.refresh_from_db()
        self.assertEqual(len(profile.game["rewards"]), 1)

    def test_wrong_grammar_answers_feed_the_mistake_queue(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{run.token}/submit/", {})
        profile = Profile.objects.get(user=self.user)
        cards = profile.game.get("cards", {})
        sources = [item.bank_question.source for item in run.items.all()]
        expected_ids = {source.split(":")[1] for source in sources if source.startswith("question:")}
        self.assertTrue(expected_ids, "grammar papers should draw re-usable question-bank items")
        self.assertEqual(set(cards), expected_ids)
        self.assertEqual(len(cards), len(expected_ids))
        self.assertTrue(all(card["due"] == timezone.localdate().isoformat() for card in cards.values()))
        # A perfect retake adds no new cards, even if it draws different questions.
        retake = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{retake.token}/submit/", payload_for(retake, correct=True))
        profile.refresh_from_db()
        self.assertEqual(set(profile.game["cards"]), expected_ids)

    def test_history_filters_pagination_and_report(self):
        self.client.force_login(self.user)
        first = start_run(self.client, "grammar-5")
        self.client.post(f"/exam-center/run/{first.token}/submit/", payload_for(first, correct=True))
        second = start_run(self.client, "vocabulary-5")
        self.client.post(f"/exam-center/run/{second.token}/submit/", {})
        third = start_run(self.client, "grammar-10")  # unfinished, stays resumable

        history = self.client.get("/exam-center/history/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.context["total"], 3)
        self.assertContains(history, "Grammar \u00b7 5 questions")
        self.assertContains(history, "Vocabulary \u00b7 5 questions")
        self.assertContains(history, "In progress")
        passed = self.client.get("/exam-center/history/?category=grammar&result=passed")
        self.assertEqual(passed.context["total"], 1)
        self.assertContains(passed, "Grammar \u00b7 5 questions")
        self.assertNotContains(passed, "Vocabulary \u00b7 5 questions")
        unfinished = self.client.get("/exam-center/history/?result=unfinished")
        self.assertEqual(unfinished.context["total"], 1)
        self.assertContains(unfinished, "Continue")
        self.assertEqual(self.client.get("/exam-center/history/?category=bogus").context["category"], "")
        self.assertEqual(self.client.get("/exam-center/history/?page=99").status_code, 200)
        self.assertContains(self.client.get("/exam-center/report/"), "Objective accuracy by skill")

        report = self.client.get("/exam-center/report/")
        self.assertEqual(report.context["finished"], 2)
        self.assertEqual(report.context["attempts"], 3)
        self.assertEqual(report.context["pass_rate"], 50)
        self.assertEqual(report.context["average"], 50)
        categories = dict(report.context["categories"])
        self.assertEqual(categories["grammar"]["attempts"], 1)
        self.assertEqual(categories["grammar"]["best"], 100)
        self.assertEqual(categories["vocabulary"]["best"], 0)
        skill_keys = {name for name, cell in report.context["skills"]}
        self.assertIn("grammar", skill_keys)
        self.assertIn("vocabulary", skill_keys)
        # Writing tasks are excluded from objective skill accuracy.
        self.assertNotIn("writing", skill_keys)
        self.assertEqual(len(report.context["trend"]), 2)
        self.assertTrue(all(row["run"].submitted_at for row in report.context["trend"]))

    def test_history_pagination_has_pages(self):
        self.client.force_login(self.user)
        now = timezone.now()
        paper = ExamPaper.objects.get(slug="grammar-5")
        for index in range(14):
            ExamRun.objects.create(user=self.user, paper=paper, started_at=now - timedelta(minutes=index),
                                   deadline=now + timedelta(minutes=10))
        page1 = self.client.get("/exam-center/history/")
        self.assertEqual(len(page1.context["page"].object_list), 12)
        self.assertTrue(page1.context["page"].has_next())
        page2 = self.client.get("/exam-center/history/?page=2")
        self.assertEqual(len(page2.context["page"].object_list), 2)

    def test_snapshot_is_immutable_when_bank_changes(self):
        self.client.force_login(self.user)
        run = start_run(self.client, "grammar-5")
        item = run.items.select_related("bank_question").order_by("position").first()
        original = item.snapshot
        data = payload_for(run, correct=True)
        bank = item.bank_question
        bank.prompt = "COMPLETELY DIFFERENT PROMPT"
        bank.explanation = "CHANGED EXPLANATION"
        bank.format = "mc"
        bank.input = "choice"
        bank.parts = []
        bank.choices = ["Only this", "And this"]
        bank.answer = ["Only this"]
        bank.save()
        self.client.post(f"/exam-center/run/{run.token}/submit/", data)
        run.refresh_from_db()
        self.assertEqual(run.score, 5)
        review = self.client.get(f"/exam-center/review/{run.token}/")
        self.assertContains(review, escape(original["prompt"]))
        self.assertNotContains(review, "COMPLETELY DIFFERENT PROMPT")
        self.assertNotContains(review, "CHANGED EXPLANATION")

