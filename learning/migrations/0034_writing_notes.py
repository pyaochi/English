from pathlib import Path

from django.db import migrations


def enrich(apps, schema_editor):
    tasks = apps.get_model("learning", "WritingTask").objects.using(schema_editor.connection.alias)
    source = Path(__file__).resolve().parents[1] / "content" / "writing_notes_v1.txt"
    notes = {}
    for line in source.read_text(encoding="utf8").splitlines():
        slug, grammar, analysis, *rubric = line.split("|")
        if slug in notes or not all([grammar, analysis, *rubric]) or len(set(rubric)) != 4:
            raise ValueError(slug)
        notes[slug] = grammar, analysis, rubric
    entries = list(tasks.filter(slug__in=notes))
    for task in entries:
        grammar, analysis, rubric = notes[task.slug]
        task.grammar = task.grammar or grammar
        task.analysis = task.analysis or analysis
        task.rubric = task.rubric or rubric
    tasks.bulk_update(entries, ["grammar", "analysis", "rubric"])


class Migration(migrations.Migration):
    dependencies = [("learning", "0033_word_notes")]
    operations = [migrations.RunPython(enrich, migrations.RunPython.noop)]
