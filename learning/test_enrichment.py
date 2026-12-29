from django.test import TestCase

from .enrichment import guide_cards, pathway_practice
from .expansion import load
from .models import GrammarGuide, Lesson, StudySet


class EnrichmentTests(TestCase):
    def test_guide_cards(self):
        cards = guide_cards()
        self.assertSetEqual(set(cards), set(GrammarGuide.objects.values_list("lesson__key", flat=True)))
        self.assertEqual(len(cards), 45)
        prompts = set()
        for pair in cards.values():
            self.assertEqual(len(pair), 2)
            for prompt, answer, example, reason in pair:
                self.assertTrue(all((prompt, answer, example, reason)))
                self.assertRegex(example, r"\*[^*]+\*")
                prompts.add(prompt)
        self.assertEqual(len(prompts), 90)
        self.assertContains(self.client.get("/grammar/grammar-present-perfect/"), "Flashcard practice")

    def test_pathway_practice(self):
        tasks = pathway_practice()
        keys = Lesson.objects.filter(unit__checkpoint_exam__isnull=False).values_list("key", flat=True)
        self.assertSetEqual(set(tasks), set(keys))
        self.assertEqual(len({task for task, answer in tasks.values() if answer.strip()}), 138)
        self.assertContains(self.client.get("/study/grammar/"), tasks["grammar"][0])

    def test_reading_tracks(self):
        for level in ("B2", "C1"):
            self.assertEqual(load("ielts", level), (6, 6))
            self.assertEqual(load("ielts", level), (6, 0))
        workshops = StudySet.objects.filter(series="ielts")
        self.assertEqual(sum(w.test.items.count() for w in workshops), 58)
        for track in ("Academic Reading", "General Training Reading"):
            self.assertEqual(workshops.filter(lesson__unit__module__title=track).count(), 6)
