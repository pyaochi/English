from pathlib import Path

from django.db import migrations


def seed(apps, schema_editor):
    alias = schema_editor.connection.alias
    words = apps.get_model("learning", "VocabularyEntry").objects.using(alias)
    groups = apps.get_model("learning", "WordCollection").objects.using(alias)
    bank = Path(__file__).resolve().parents[1] / "content" / "words_v1.txt"
    tiers = dict(zip(("A1", "A2", "B1", "B2", "C1", "C2"), (
        "beginner", "elementary", "intermediate", "upper-intermediate", "advanced", "advanced")))
    collections = {}
    seen = set()
    for line in bank.read_text(encoding="utf8").splitlines():
        if line.startswith("#"):
            slug, name = line[1:].split("|")
            group, _ = groups.get_or_create(slug=slug, defaults={"name": name, "position": len(collections)+1})
            collections[slug] = group
            continue
        term, level, pos, ipa, sound, definition, example, second, synonyms, antonyms, usage = line.split("|")
        if term.casefold() in seen or example.count("~") != 1:
            raise ValueError(f"Check word bank entry: {term}")
        seen.add(term.casefold())
        fields = dict(level_id=level, part_of_speech=pos, ipa=ipa, pronunciation=sound,
                      definition=definition, example=example.replace("~", term), second_example=second,
                      synonyms=synonyms, antonyms=antonyms, usage=usage)
        word, created = words.get_or_create(term__iexact=term, defaults={"term": term, **fields})
        if not created:
            for key, value in fields.items():
                if not getattr(word, key):
                    setattr(word, key, value)
            word.save(using=alias)
        word.collections.add(group, collections[tiers[level]])
    words.get(term__iexact="borrow").collections.add(collections["confused"])


class Migration(migrations.Migration):
    dependencies = [("learning", "0010_vocabulary")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
