import csv
import re

from django.test import SimpleTestCase

from .expansion import ROOT, comprehension


class ReadingArchiveTests(SimpleTestCase):
    def test_numbered_evidence_and_attribution(self):
        folder = ROOT / "reading"
        with (folder / "sources.tsv").open(encoding="utf8", newline="") as source:
            sources = list(csv.DictReader(source, delimiter="\t"))
        credits = {row["exercise"]: row for row in sources}
        self.assertEqual(len(credits), len(sources))
        self.assertGreaterEqual(len(credits), 353)
        passages = set()
        for path in folder.glob("*-archive-*.txt"):
            for row in comprehension(path, "reading", path.name[:2]):
                key = row["key"].removeprefix("plus-reading-")
                with self.subTest(key=key):
                    credit = credits.pop(key)
                    self.assertIn(credit["article"], row["gloss"])
                    self.assertIn(credit["licence"], row["gloss"])
                    self.assertTrue(credit["question_ids"])
                    passage = re.sub(r"(?m)^\(\d+\) ", "", row["text"])
                    self.assertNotIn(passage, passages)
                    passages.add(passage)
                    self.assertEqual(len(row["questions"]), 4)
                    for prompt, choices, why in row["questions"]:
                        evidence = why.split("” — ", 1)[0].removeprefix("“")
                        answer = choices[0]
                        if answer.startswith("Sentence "):
                            number = answer.removeprefix("Sentence ")
                            self.assertIn(f"({number}) {evidence}", row["text"])
                        elif match := re.search(r"What does “(.+?)” do in sentence (\d+)\?", prompt):
                            self.assertIn(match[1], evidence)
                            self.assertIn(f"({match[2]}) {evidence}", row["text"])
                        else:
                            self.assertIn(answer, evidence)
        self.assertFalse(credits)
