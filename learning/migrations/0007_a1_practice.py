from pathlib import Path
from random import Random

from django.db import migrations


def expand(apps, schema_editor):
    def rows(name):
        return apps.get_model("learning", name).objects.using(schema_editor.connection.alias)

    pack = Path(__file__).resolve().parents[1] / "content/v1/a1_checkpoints.txt"
    rng = Random(81)
    unit = 0
    for line in pack.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            unit += 1
            position = 0
            continue
        position += 1
        task, prompt, correct, b, c, explanation = line.split("|")
        item = rows("ExamQuestion").get(exam__path_key=f"a1-{unit}", position=position)
        original = rows("Question").get(pk=item.question_id)
        exercise = rows("Exercise").get(pk=original.exercise_id)
        if unit > 1:
            rows("Lesson").filter(pk=exercise.lesson_id).update(task=task)
        rows("Exercise").filter(pk=exercise.pk).update(instructions=task)
        question, created = rows("Question").get_or_create(
            exercise_id=exercise.pk, position=3,
            defaults={"kind": "choice", "prompt": prompt, "explanation": explanation})
        if created:
            options = [correct, b, c]
            rng.shuffle(options)
            for i, text in enumerate(options, 1):
                rows("Answer").create(question_id=question.pk, position=i, text=text, correct=text == correct)
        if not rows("ExamResponse").filter(item_id=item.pk).exists():
            rows("ExamQuestion").filter(pk=item.pk).update(question_id=question.pk)


class Migration(migrations.Migration):
    dependencies = [("learning", "0006_cefr_courses")]
    operations = [migrations.RunPython(expand, migrations.RunPython.noop)]
