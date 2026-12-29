"""Load course and recorded comprehension files one pack at a time."""
import os
from pathlib import Path
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mastery.settings")
import django
django.setup()

from learning.expansion import ROOT, comprehension, import_rows, lessons, norm


def apply(series):
    course = series == "course"
    seen = set()
    totals = {}
    for path in sorted((ROOT / series).glob("*-field-*.txt")):
        level = path.name[:2]
        batch = list(lessons(path) if course else comprehension(path, series, level))
        if not 1 <= len(batch) <= 10:
            raise ValueError(path)
        for row in batch:
            for prompt, _, _ in row["questions"]:
                if norm(prompt) in seen:
                    raise ValueError(prompt)
                seen.add(norm(prompt))
            if not course:
                audio = ROOT.parents[2] / "static/listening/workshops" / (row["key"] + ".wav")
                with wave.open(str(audio)) as track:
                    if track.getnframes() < 5 * track.getframerate() or not any(track.readframes(track.getnframes())):
                        raise ValueError(audio)
        verified, new = import_rows(series, level, batch)
        totals[level] = totals.get(level, 0) + verified
        print(f"{path.name}: {verified} verified, {new} new")
    print(series, totals, len(seen), "questions")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", choices=["course", "listening"])
    apply(parser.parse_args().series)
