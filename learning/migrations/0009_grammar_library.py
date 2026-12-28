"""Seed the versioned grammar library without changing path prerequisites."""
import re
from pathlib import Path
from random import Random

from django.db import migrations
from django.db.models import Max


def load(apps, schema_editor):
    def rows(name):
        return apps.get_model("learning", name).objects.using(schema_editor.connection.alias)

    rng = Random(111)
    folder = Path(__file__).resolve().parents[1] / "content/grammar_v1"
    for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
        position = rows("Course").filter(level_id=level).aggregate(n=Max("position"))["n"] or 0
        course, _ = rows("Course").get_or_create(
            slug=f"grammar-library-{level.lower()}",
            defaults={"title": f"{level} Grammar", "level_id": level, "position": position + 1})
        module, _ = rows("Module").get_or_create(
            course_id=course.pk, position=1, defaults={"title": "Grammar reference"})
        unit, _ = rows("Unit").get_or_create(
            module_id=module.pk, position=1, defaults={"title": f"{level} grammar lessons"})
        groups = (folder / f"{level}.txt").read_text(encoding="utf8").strip().split("\n\n")
        for index, group in enumerate(groups, 1):
            header, objective, summary, detail, examples, task, *checks = group.splitlines()
            slug, topic, title = header[1:].split("|")
            key = f"grammar-{slug}"
            if len(checks) != 15 or len(examples.split("|")) < 2:
                raise ValueError(f"Incomplete grammar lesson: {key}")
            lesson, _ = rows("Lesson").get_or_create(key=key, defaults={
                "title": title, "skill": "grammar", "unit_id": unit.pk, "position": index,
                "published": True, "concept": summary, "example": examples, "task": task})
            if rows("GrammarGuide").filter(lesson_id=lesson.pk).exists():
                continue
            exams = {}
            for number, (kind, label, questions) in enumerate([
                ("practice", "Guided practice", checks[:2]), ("quiz", "Quiz", checks[2:5]),
                ("assessment", "Assessment", checks[5:]),
            ], 1):
                exercise, _ = rows("Exercise").get_or_create(
                    lesson_id=lesson.pk, position=number,
                    defaults={"title": label, "instructions": "Choose the best completion."})
                if number > 1:
                    exam, _ = rows("Examination").get_or_create(
                        level_id=level, title=f"{title} · {label}", kind=kind)
                    exams[f"{kind}_id"] = exam.pk
                for n, line in enumerate(questions, 1):
                    sentence, explanation = line.split("|")
                    match = re.fullmatch(r"([^\[\]]*)\[([^/\[\]]+)/([^/\[\]]+)\]([^\[\]]*)", sentence)
                    if not match or not explanation:
                        raise ValueError(f"Invalid grammar question: {line}")
                    start, correct, wrong, end = match.groups()
                    q, created = rows("Question").get_or_create(
                        exercise_id=exercise.pk, position=n, defaults={
                            "kind": "choice", "prompt": f"{start}___{end}", "explanation": explanation})
                    if created:
                        options = [correct, wrong]
                        rng.shuffle(options)
                        for i, option in enumerate(options, 1):
                            rows("Answer").create(question_id=q.pk, position=i, text=option, correct=option == correct)
                    if number > 1:
                        rows("ExamQuestion").get_or_create(
                            exam_id=exam.pk, question_id=q.pk, position=n, defaults={"section": level})
            rows("GrammarGuide").create(
                lesson_id=lesson.pk, topic=topic, objective=objective, detail=detail.replace("\\n", "\n\n"), **exams)


class Migration(migrations.Migration):
    dependencies = [("learning", "0008_grammar_guides")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
