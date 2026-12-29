"""Validate the Pages vocabulary extension in reading order, 50 entries per transaction."""
import os
import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mastery.settings")
import django

django.setup()
from django.db import transaction
from learning.expansion import LEVELS, ROOT, import_rows, norm, word_pack
from learning.models import VocabularyEntry


def main():
    rows = [row for level in LEVELS for row in
            word_pack(ROOT / "words" / f"{level}-lexicon.txt", level)]
    keys = {norm(row["key"]) for row in rows}
    if len(rows) != 1830 or len(keys) != len(rows):
        raise ValueError("Expected 1,830 distinct terms")
    texts = set()
    for old in VocabularyEntry.objects.exclude(term__in=keys):
        texts.update(map(norm, (old.definition, old.example, old.second_example)))
    for start in range(0, len(rows), 50):
        batch = rows[start:start + 50]
        created = 0
        with transaction.atomic():
            for row in batch:
                for field in ("definition", "example", "second_example"):
                    value = norm(row["fields"][field])
                    if not value or value in texts:
                        raise ValueError(f"Duplicate {field}: {row['key']}")
                    texts.add(value)
            for level, group in groupby(batch, key=lambda r: r["level"]):
                _, count = import_rows("words", level, list(group))
                created += count
        print(f"Batch {start//50+1}: {len(batch)} verified, {created} new")


if __name__ == "__main__":
    main()
