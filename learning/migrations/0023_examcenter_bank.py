"""Seed examination-center categories, papers and the tagged question bank.

The seed is deterministic and validates that every paper blueprint can be
filled with unique questions before writing anything.
"""
from django.db import migrations

from learning import exam_seed


def load(apps, schema_editor):
    stats = exam_seed.seed(apps)
    print(f"\n  exam center: {stats['categories']} categories, {stats['papers']} papers, "
          f"{stats['questions']} bank questions ({stats['created']} new)")


class Migration(migrations.Migration):
    dependencies = [("learning", "0022_examcenter")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
