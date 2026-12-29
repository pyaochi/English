"""Apply each ten-activity reading or writing pack in its own transaction."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mastery.settings")
import django
django.setup()

from learning.expansion import ROOT, assignments, comprehension, import_rows


def apply(series):
    total = added = 0
    paths = sorted((ROOT / series).glob("*-*.txt"))
    for path in paths:
        if path.stem.split("-")[1] not in ("study", "archive", "studio"):
            continue
        level = path.name[:2]
        rows = list(assignments(path, level) if series == "writing"
                    else comprehension(path, series, level))
        if not 1 <= len(rows) <= 10:
            raise ValueError(path)
        verified, new = import_rows(series, level, rows)
        print(f"{path.name}: {verified} verified, {new} new")
        total += verified
        added += new
    print(f"{series}: {total} verified, {added} new")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", choices=["reading", "writing"])
    apply(parser.parse_args().series)
