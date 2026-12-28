import json
from pathlib import Path
from random import Random

from django.db import migrations


def load(apps, schema_editor):
    def rows(name):
        return apps.get_model("learning", name).objects.using(schema_editor.connection.alias)

    folder = Path(__file__).resolve().parents[1] / "content"
    def blocks(name):
        for block in (folder / name).read_text(encoding="utf8").strip().split("\n\n"):
            head, *lines = block.splitlines()
            yield head[1:], lines

    times = json.loads((folder / "listening_times_v1.json").read_text(encoding="utf8"))
    tasks = dict(blocks("listening_questions_v1.txt"))
    accents = {"alba": "Scottish", "north": "Northern English", "lj": "American"}
    kinds = {"mc": "choice", "match": "match", "gap": "gap", "note": "gap", "short": "text"}
    for i, (head, lines) in enumerate(blocks("listening_v1.txt")):
        level, slug, title, genre, strategy = head.split("|")
        if rows("ListeningTrack").filter(slug=slug).exists():
            continue
        cues = []
        for line, start in zip(lines, times[slug]["starts"], strict=True):
            voice, speaker, text = line.split("|")
            cues.append(dict(start=start, speaker=speaker, text=text, accent=accents[voice]))
        exam = rows("Examination").create(kind="assessment", title=title, level_id=level)
        rows("ListeningTrack").create(exam_id=exam.pk, slug=slug, genre=genre, strategy=strategy,
                                     cues=cues, seconds=times[slug]["seconds"],
                                     accents=", ".join(dict.fromkeys(c["accent"] for c in cues)))
        lesson_key = "listening" if not i else f"{level.lower()}-{i % 3 + 1}-listening"
        exercise = rows("Exercise").create(lesson_id=rows("Lesson").get(key=lesson_key).pk,
                                            title=title, position=100, instructions=strategy)
        rng = Random(slug)
        for n, line in enumerate(tasks[slug], 1):
            section, cue, prompt, values, explanation = line.split("|")
            if not 1 <= int(cue) <= len(cues) or not explanation:
                raise ValueError(line)
            question = rows("Question").create(exercise_id=exercise.pk, position=n, kind=kinds[section],
                                                prompt=prompt, explanation=explanation,
                                                audio_url=f"/static/listening/{slug}.mp3#t={cues[int(cue)-1]['start']}")
            choices = values.split("/")
            correct = choices[0]
            if section in ("mc", "match"):
                rng.shuffle(choices)
            for pos, text in enumerate(choices, 1):
                rows("Answer").create(question_id=question.pk, position=pos, text=text,
                                      correct=section not in ("mc", "match") or text == correct)
            rows("ExamQuestion").create(exam_id=exam.pk, question_id=question.pk, position=n, section=section)


class Migration(migrations.Migration):
    dependencies = [("learning", "0018_listening")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
