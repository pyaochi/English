from pathlib import Path
from random import Random

from django.db import migrations


def load(apps, schema_editor):
    def rows(model):
        return apps.get_model("learning", model).objects.using(schema_editor.connection.alias)

    source = Path(__file__).resolve().parents[1] / "content/reading_v1.txt"
    lengths = {"short": 3, "medium": 6, "long": 10}
    labels = {"T": "True", "F": "False", "NG": "Not Given", "Y": "Yes", "N": "No"}
    for block in source.read_text(encoding="utf8").strip().split("\n\n"):
        header, *lines = block.splitlines()
        level, length, slug, title, genre, skill = header[1:].split("|")
        if rows("ReadingPaper").filter(slug=slug).exists():
            continue
        size = lengths[length]
        paragraphs, questions = lines[:-size], lines[-size:]
        if not paragraphs or any(line.startswith("?") for line in paragraphs):
            raise ValueError(slug)
        exam = rows("Examination").create(title=title, level_id=level, kind="assessment")
        rows("ReadingPaper").create(exam_id=exam.pk, slug=slug, genre=genre, skill=skill,
                                    length=length, passage="\n\n".join(paragraphs))
        index = list(lengths).index(length) + 1
        key = "reading" if (level, index) == ("A1", 1) else f"{level.lower()}-{index}-reading"
        lesson = rows("Lesson").get(key=key)
        exercise = rows("Exercise").create(lesson_id=lesson.pk, title=title, position=100,
                                            instructions="Use the passage as your evidence.")
        rng = Random(slug)
        for n, line in enumerate(questions, 1):
            tag, prompt, *parts = line.split("|")
            section = tag.removeprefix("?")
            kind = {"mc": "choice", "heading": "match", "info": "match", "tf": "boolean",
                    "view": "choice", "fact": "choice", "short": "text",
                    "gap": "gap", "summary": "gap"}[section]
            if section in ("mc", "heading", "info"):
                choices = [(i == 0, *part.split(":", 1)) for i, part in enumerate(parts)]
                evidence = choices[0][2]
                if section == "info":
                    choices.sort(key=lambda row: row[1])
                else:
                    rng.shuffle(choices)
            else:
                key, evidence = parts
                if kind in ("gap", "text"):
                    choices = [(True, text, "") for text in key.split("/")]
                else:
                    options = {"tf": ["T", "F"], "fact": ["T", "F", "NG"],
                               "view": ["Y", "N", "NG"]}[section]
                    choices = [(code == key, labels[code], "") for code in options]
            if not evidence or not any(c[0] for c in choices):
                raise ValueError(line)
            q = rows("Question").create(exercise_id=exercise.pk, position=n, prompt=prompt,
                                         kind=kind, explanation=evidence)
            for pos, (correct, text, reason) in enumerate(choices, 1):
                rows("Answer").create(question_id=q.pk, position=pos, text=text,
                                      correct=correct, match_text=reason)
            rows("ExamQuestion").create(exam_id=exam.pk, question_id=q.pk, position=n, section=section)


class Migration(migrations.Migration):
    dependencies = [("learning", "0012_reading_papers")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
