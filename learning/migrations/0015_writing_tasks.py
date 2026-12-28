from pathlib import Path

from django.db import migrations


def load(apps, schema_editor):
    tasks = apps.get_model("learning", "WritingTask").objects.using(schema_editor.connection.alias)
    source = Path(__file__).resolve().parents[1] / "content/writing_v1.txt"
    for i, block in enumerate(source.read_text(encoding="utf8").strip().split("\n\n"), 1):
        header, lesson, prompt, template, sample, vocabulary, revision = block.splitlines()
        level, slug, title, target, keywords = header[1:].split("|")
        tasks.get_or_create(slug=slug, defaults=dict(
            position=i, title=title, level_id=level, target=int(target), keywords=keywords,
            lesson=lesson, prompt=prompt, template=template.replace("\\n", "\n"),
            sample=sample.replace("\\n", "\n"), vocabulary=vocabulary, revision=revision))


class Migration(migrations.Migration):
    dependencies = [("learning", "0014_writing")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
