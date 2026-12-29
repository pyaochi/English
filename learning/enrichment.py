"""Additional ungraded activities shared by Django and the public export."""
from functools import cache
from pathlib import Path

ROOT = Path(__file__).parent / "content" / "plus"


@cache
def guide_cards():
    cards = {}
    for line in (ROOT / "guide-cards.txt").read_text(encoding="utf8").splitlines():
        slug, prompt, answer, example, reason = line.split("|")
        cards.setdefault("grammar-" + slug, []).append((prompt, answer, example, reason))
    return cards


@cache
def pathway_practice():
    practice = {}
    for line in (ROOT / "pathway-practice.txt").read_text(encoding="utf8").splitlines():
        key, task, solution = line.split("|")
        if key in practice:
            raise ValueError(f"Duplicate pathway task: {key}")
        practice[key] = (task, solution)
    return practice
