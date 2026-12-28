"""Read-only editorial checks for one new lesson file before its first import."""
from difflib import SequenceMatcher
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mastery.settings")
import django

django.setup()
from learning.expansion import ROOT, lessons, norm, validate
from learning.models import ExamBankQuestion, Question, Lesson


def review(filename):
    rows = list(lessons(ROOT / "course" / filename))
    known = {norm(x) for x in Question.objects.values_list("prompt", flat=True)}
    known.update(norm(x) for x in ExamBankQuestion.objects.filter(active=True).values_list("prompt", flat=True))
    titles = {norm(x) for x in Lesson.objects.values_list("title", flat=True)}
    for row in rows:
        title = norm(row["title"])
        if title in titles:
            raise ValueError(f"Repeated title: {title}")
        titles.add(title)
        validate(row, set())
        for prompt, choices, why in row["questions"]:
            text = norm(prompt)
            if text in known or text.count("___") != 1:
                raise ValueError(f"Check prompt: {text}")
            match = SequenceMatcher(None, "", text)
            for previous in known:
                match.set_seq1(previous)
                if match.real_quick_ratio() >= .86 and match.quick_ratio() >= .86 and match.ratio() >= .86:
                    print("Compare:", ascii((previous, text, choices)))
            known.add(text)
    print(f"{len(rows)} lessons, {sum(len(row['questions']) for row in rows)} questions checked")


if __name__ == "__main__":
    review(sys.argv[1])
