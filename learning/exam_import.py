"""Catalog, blueprint and deterministic import helpers for the examination center.

This module deliberately has no Django imports so migrations, management commands
and pure unit tests can share the same blueprint logic.
"""
import hashlib
import json
import re
from pathlib import Path

SIZES = (5, 10, 15, 20, 30, 50, 75, 100)
BASE_MINUTES = {5: 8, 10: 15, 15: 20, 20: 25, 30: 40, 50: 60, 60: 70, 75: 85, 100: 110}
CONTENT = Path(__file__).resolve().parent / "content"

CATEGORIES = [
    ("grammar", "Grammar", "Test tense, agreement, articles, modals and sentence structure across A1-C2.", "book-open-text"),
    ("vocabulary", "Vocabulary", "Choose words from meaning, then spell them and use them in context.", "layers"),
    ("reading", "Reading", "Read original passages and find main ideas, details, inferences and writer attitude.", "book-open"),
    ("writing", "Writing", "Edit sentences, repair spelling and complete timed extended writing with transparent local rubric feedback.", "pen-line"),
    ("speaking", "Speaking", "Choose natural functional language for everyday, professional and advanced spoken situations.", "mic"),
    ("listening", "Listening", "Replay original recordings in three accents and answer detail, inference and note questions.", "headphones"),
    ("sentence", "Sentence construction", "Arrange words into sentences and correct errors in grammar, word order and punctuation.", "route"),
    ("spelling", "Spelling", "Spell words from meaning and fix misspellings drawn from the vocabulary bank.", "notebook-pen"),
    ("mixed", "Mixed English proficiency", "Sample every skill and format in one balanced English proficiency test.", "target"),
    ("placement", "CEFR placement", "Take the official placement test or a timed diagnostic simulation from A1 to C2.", "graduation-cap"),
    ("module", "Module assessments", "Open the checkpoints that complete your course units and unlock the next step.", "award"),
    ("level", "Level assessments", "Practise a full level with 20-100 mixed questions, or sit the official level examination.", "chart-no-axes-column"),
    ("mastery", "Mastery examinations", "Sit the official mastery examinations for CEFR credit or prepare with a longer timed mock.", "circle-check-big"),
]
CATEGORY_TITLES = {key: title for key, title, *_ in CATEGORIES}
LEVEL_CODES = ("A1", "A2", "B1", "B2", "C1", "C2")
SIMPLE_CATEGORIES = ("grammar", "vocabulary", "reading", "listening", "speaking", "sentence", "spelling")
SKILL_WEIGHTS = [("grammar", 25), ("vocabulary", 15), ("reading", 15), ("listening", 10),
                 ("sentence", 15), ("spelling", 10), ("speaking", 10)]
SKILL_ORDER = ("grammar", "vocabulary", "spelling", "sentence", "speaking", "reading", "listening", "writing")
TASK_COUNT = {
    "writing": {5: 1, 10: 1, 15: 1, 20: 1, 30: 2, 50: 3, 75: 4, 100: 5},
    "mixed": {5: 0, 10: 0, 15: 1, 20: 1, 30: 1, 50: 2, 75: 3, 100: 4},
}

FORMATS = {
    "transform": "Sentence transformation", "inflect": "Word inflection",
    "identify": "Identify a grammatical element",
    "mc": "Multiple choice", "gap": "Fill in the blank", "match": "Matching", "tf": "True or false",
    "correction": "Sentence correction", "arrange": "Word arrangement", "short": "Short answer",
    "reading": "Reading comprehension", "listening": "Listening comprehension", "writing": "Writing task",
}
INPUTS = {"choice": "Choose one", "typed": "Type an answer", "match": "Match the parts",
          "writing": "Extended writing"}


def fingerprint(question):
    def get(name, default=None):
        if isinstance(question, dict):
            return question.get(name, default)
        return getattr(question, name, default)

    values = {
        "level": get("level_id") or get("level"),
        "format": get("format"),
        "input": get("input"),
        "prompt": " ".join((get("prompt") or "").casefold().split()),
        "passage": " ".join((get("passage") or "").casefold().split()),
        "audio": get("audio_url") or "",
        "choices": get("choices") or [],
        "parts": get("parts") or [],
        "answer": get("answer") or [],
    }
    return hashlib.sha256(json.dumps(values, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest()


def normalized(value):
    return " ".join(str(value).casefold().replace("\u2019", "'").replace("\u2018", "'").split())


def words(value):
    return re.findall(r"[^\W_]+(?:['\u2019-][^\W_]+)*", str(value).casefold().replace("\u2019", "'"))


def allocate(total, weights, caps):
    """Give ``total`` slots to weighted groups without exceeding capacities.

    Every group with spare capacity receives one representative item first (in
    weight order) when there are enough slots; remaining slots use a highest
    averages rule. Raises ValueError when the pool cannot fill the paper.
    """
    if total < 0:
        raise ValueError("Negative allocation")
    if total == 0:
        return {}
    keys = [k for k in weights if caps.get(k, 0) > 0]
    if sum(caps[k] for k in keys) < total:
        raise ValueError(f"Pool too small: need {total}, have {sum(caps[k] for k in keys)}")
    counts = {k: 0 for k in weights}
    minimum = min(len(keys), total)
    for key in sorted(keys, key=lambda k: (-weights[k], list(weights).index(k)))[:minimum]:
        counts[key] = 1
    left = total - sum(counts.values())
    while left:
        options = [k for k in keys if counts[k] < caps[k]]
        best = max(options, key=lambda k: (weights[k] / (counts[k] + 1), weights[k],
                                           -list(weights).index(k)))
        counts[best] += 1
        left -= 1
    return {k: v for k, v in counts.items() if v}


def level_capacities(metas, category, level):
    """Available objective items at one CEFR level, counted per skill."""
    caps = {}
    for meta in metas:
        if category not in meta["tags"] or meta["level"] != level or meta["format"] == "writing":
            continue
        for skill, _ in SKILL_WEIGHTS:
            if skill in meta["tags"]:
                caps[skill] = caps.get(skill, 0) + 1
                break
    return caps


def buckets(category, level, size, capacities=None):
    """Selection buckets for a paper. Each bucket has ``need`` plus filters.

    ``capacities`` (skill -> available items) is used by level and mastery
    papers so proportional targets never exceed a small per-level pool.

    Filters are combined with AND against bank metadata: ``skill`` (a skill tag
    must be present), ``level`` (exact CEFR level), ``format`` (exact format),
    ``exclude_format`` (format must differ). The paper category tag is always
    required by the caller.
    """
    if size not in SIZES:
        raise ValueError(f"Unsupported size: {size}")
    if category in SIMPLE_CATEGORIES:
        return [{"need": size}]
    if category == "writing":
        tasks = TASK_COUNT["writing"][size]
        return [{"need": tasks, "format": "writing"},
                {"need": size - tasks, "exclude_format": "writing"}]
    if category == "mixed":
        tasks = TASK_COUNT["mixed"][size]
        counts = allocate(size - tasks, dict(SKILL_WEIGHTS),
                          {k: 10 ** 6 for k, _ in SKILL_WEIGHTS})
        result = [{"need": n, "skill": skill, "exclude_format": "writing"} for skill, n in counts.items()]
        if tasks:
            result.append({"need": tasks, "format": "writing"})
        return result
    if category == "placement":
        counts = allocate(size, {code: 1 for code in LEVEL_CODES},
                          {code: 10 ** 6 for code in LEVEL_CODES})
        return [{"need": n, "level": code, "exclude_format": "writing"} for code, n in counts.items()]
    if category in ("level", "mastery"):
        if level not in LEVEL_CODES:
            raise ValueError("Level paper needs a CEFR level")
        caps = {skill: 10 ** 6 for skill, _ in SKILL_WEIGHTS}
        if capacities is not None:
            caps.update({skill: int(capacities.get(skill, 0)) for skill, _ in SKILL_WEIGHTS})
        counts = allocate(size, dict(SKILL_WEIGHTS), caps)
        return [{"need": n, "skill": skill, "exclude_format": "writing"} for skill, n in counts.items()]
    raise ValueError(f"Unknown category: {category}")


def eligible(meta, category, bucket, paper_level=None):
    if category not in meta["tags"]:
        return False
    if paper_level and meta["level"] != paper_level:
        return False
    if bucket.get("skill") and bucket["skill"] not in meta["tags"]:
        return False
    if bucket.get("level") and meta["level"] != bucket["level"]:
        return False
    if bucket.get("format") and meta["format"] != bucket["format"]:
        return False
    if bucket.get("exclude_format") and meta["format"] == bucket["exclude_format"]:
        return False
    return True


def display_skill(tags):
    for skill in SKILL_ORDER:
        if skill in tags:
            return skill
    return "grammar"


def paper_plan():
    """Return category rows and deterministic blueprint rows. No Django imports."""
    categories = [dict(key=key, title=title, description=description, icon=icon, position=index + 1)
                  for index, (key, title, description, icon) in enumerate(CATEGORIES)]
    papers = []

    def add(cat, level, size, title, duration, threshold, description):
        slug = f"{cat}-{level.lower()}-{size}" if level else f"{cat}-{size}"
        papers.append(dict(category=cat, level=level, size=size, slug=slug, title=title,
                           duration_minutes=duration, pass_percent=threshold, description=description))

    for key, title, description, _ in CATEGORIES[:9]:
        for size in SIZES:
            duration = BASE_MINUTES[size]
            extra = ""
            tasks = TASK_COUNT.get(key, {}).get(size, 0)
            if tasks:
                duration += tasks * 15
                extra = (f" Includes {tasks} extended writing task{'s' if tasks > 1 else ''} "
                         f"worth {'5 points each' if tasks > 1 else '5 points'}, "
                         "scored with a transparent local rubric.")
            add(key, None, size, f"{title} \u00b7 {size} questions", duration, 60, description + extra)
    for size in (30, 50, 75, 100):
        add("placement", None, size, f"CEFR placement simulation \u00b7 {size} questions", BASE_MINUTES[size], 60,
            "A diagnostic sample balanced across all six CEFR levels. It recommends a starting level but does not "
            "award pathway credit; the official placement test remains at /assessment/placement/.")
    for level in LEVEL_CODES:
        for size in (20, 30, 50, 75, 100):
            add("level", level, size, f"{level} level assessment \u00b7 {size} questions", BASE_MINUTES[size], 60,
                f"Mixed practice at {level}. Practice results do not clear a CEFR level; use the official "
                "examination on the Learning Path for credit.")
        for size in (50, 75, 100):
            add("mastery", level, size, f"{level} mastery mock \u00b7 {size} questions", BASE_MINUTES[size], 70,
                f"A longer timed rehearsal at {level}. Mocks give detailed feedback but no CEFR credit; the "
                f"official mastery examination remains at /assessment/{level.lower()}/.")
    return categories, papers
