from pathlib import Path

from django.db import migrations


def seed(apps, schema_editor):
    lessons = apps.get_model("learning", "SpeakingLesson").objects.using(schema_editor.connection.alias)
    source = Path(__file__).resolve().parents[1] / "content/speaking_v1.txt"
    for i, block in enumerate(source.read_text(encoding="utf8").strip().split("\n\n"), 1):
        header, focus, practice, examples, *turns = block.splitlines()
        level, slug, title, mode = header[1:].split("|")
        prompts = []
        for line in turns:
            question, model, tip = line.split("|")
            prompts.append(dict(question=question, model=model, tip=tip))
        if len(prompts) != 3 or mode not in ("repeat", "talk"):
            raise ValueError(slug)
        lessons.get_or_create(slug=slug, defaults=dict(
            title=title, position=i, level_id=level, repeat=mode == "repeat",
            focus=focus, practice=practice, prompts=prompts,
            examples=[pair.split("|") for pair in examples.split(";")]))


class Migration(migrations.Migration):
    dependencies = [("learning", "0016_speaking")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
