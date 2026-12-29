from pathlib import Path

from django.db import migrations


def enrich(apps, schema_editor):
    words = apps.get_model("learning", "VocabularyEntry").objects.using(schema_editor.connection.alias)
    source = Path(__file__).resolve().parents[1] / "content" / "word_notes_v1.txt"
    notes = {}
    for line in source.read_text(encoding="utf8").splitlines():
        term, forms, pairs, mistake = line.split("|")
        if term in notes or not all((forms, pairs, mistake)):
            raise ValueError(term)
        notes[term] = (forms, pairs, mistake)
    entries = list(words.filter(term__in=notes))
    for word in entries:
        forms, pairs, mistake = notes[word.term]
        word.related_forms = word.related_forms or forms
        word.collocations = word.collocations or pairs
        word.mistake = word.mistake or mistake
    words.bulk_update(entries, ["related_forms", "collocations", "mistake"])


class Migration(migrations.Migration):
    dependencies = [("learning", "0032_guide_independent_practice")]
    operations = [migrations.RunPython(enrich, migrations.RunPython.noop)]
