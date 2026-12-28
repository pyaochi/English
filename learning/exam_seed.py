"""Deterministic seed for the examination center.

``seed(apps)`` accepts a Django app registry (``django.apps.apps`` or the
historical registry in a migration). It is idempotent: categories, papers and
bank questions are matched by key or fingerprint, and new curated items can be
added later without touching existing rows or past exam snapshots.
"""
import hashlib
from random import Random

from . import exam_import
from .content import examcenter_v1 as content


def _compact(value):
    return " ".join(value.casefold().split())


def _rng(*parts):
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf8")).hexdigest()
    return Random(int(digest[:16], 16))


def _extras(objective=True):
    return ["mixed", "placement", "level", "mastery"] if objective else []


def _item(level, fmt, inp, prompt, explanation, *, tags, source, choices=None, answer=None,
          passage="", audio_url="", audio_base="", parts=None, points=1, rubric=None):
    return {
        "level": level, "format": fmt, "input": inp, "prompt": prompt.strip(),
        "passage": passage or "", "audio_url": audio_url or "", "audio_base": audio_base or "",
        "choices": choices or [], "parts": parts or [], "answer": answer or [],
        "explanation": explanation.strip(), "points": points, "rubric": rubric or {},
        "source": source, "tags": list(dict.fromkeys(tags)),
    }


def _safe_choice(value, choices):
    return len(choices) >= 2 and len(set(choices)) == len(choices) and len(value) == 1 \
        and value[0] in choices and all(str(c).strip() for c in choices)


grammar_extras = {
    "curated:matching:4": ("Verb patterns", "Match a verb phrase to the complement it licenses."),
    "curated:short:2": ("Irregular past", "Recall the simple past form of go."),
    "curated:short:6": ("Time expressions", "Mark the starting point of a continuing situation."),
}


def guide_metadata(questions):
    return {pk: (title, objective) for pk, title, objective in questions.filter(
        exercise__lesson__guide__isnull=False).values_list(
            "pk", "exercise__lesson__title", "exercise__lesson__guide__objective")}


def bank_items(apps):
    """Build every bank item as a plain dict. No writes happen here."""
    def rows(name):
        return apps.get_model("learning", name).objects

    items = []

    # ---- Grammar: verified explained multiple choice from the grammar library ----
    grammar = rows("Question").filter(exercise__lesson__guide__isnull=False).select_related(
        "exercise__lesson__unit__module__course").prefetch_related("answers").order_by("pk")
    for question in grammar:
        answers = list(question.answers.all())
        choices = [a.text for a in answers]
        correct = [a.text for a in answers if a.correct]
        if not _safe_choice(correct, choices) or len(correct) != 1:
            continue
        level = question.exercise.lesson.unit.module.course.level_id
        if not level:
            continue
        prompt = question.prompt.strip()
        if not exam_import.words(prompt):
            # A few punctuation items in the grammar library use "___" as their
            # prompt and put complete sentence pairs in the options.
            prompt = "Which sentence is correctly punctuated?"
        items.append(_item(
            level, "mc", "choice", prompt,
            question.explanation or f"The correct completion is \u201c{correct[0]}\u201d.",
            choices=choices, answer=[correct[0]], tags=["grammar", *_extras()],
            source=f"question:{question.pk}"))

    # ---- Reading: original passages and verified questions ----
    for paper in rows("ReadingPaper").select_related("exam").prefetch_related(
            "exam__items__question__answers").order_by("pk"):
        exam = paper.exam
        if not exam.level_id or not paper.passage.strip():
            continue
        for placed in exam.items.all():
            question = placed.question
            answers = list(question.answers.all())
            choices = [a.text for a in answers]
            correct = [a.text for a in answers if a.correct]
            section = placed.section
            if section in ("tf", "fact", "view") or question.kind == "boolean":
                fmt, inp = "tf", "choice"
                if not _safe_choice(correct, choices) or len(correct) != 1:
                    continue
                item_choices, item_answer = choices, [correct[0]]
            elif question.kind in ("choice", "match"):
                fmt, inp = "mc", "choice"
                if not _safe_choice(correct, choices) or len(correct) != 1:
                    continue
                item_choices, item_answer = choices, [correct[0]]
            elif question.kind in ("gap", "text"):
                fmt, inp = ("gap" if question.kind == "gap" else "reading"), "typed"
                if not correct:
                    continue
                item_choices, item_answer = [], correct[:20]
            else:
                continue
            items.append(_item(
                exam.level_id, fmt, inp, question.prompt,
                question.explanation or "Compare the answer with the passage.",
                choices=item_choices, answer=item_answer, passage=paper.passage,
                tags=["reading", *_extras()], source=f"question:{question.pk}"))

    # ---- Listening: questions attached to bundled recordings ----
    for track in rows("ListeningTrack").select_related("exam").prefetch_related(
            "exam__items__question__answers").order_by("pk"):
        exam = track.exam
        if not exam.level_id:
            continue
        base = f"/static/listening/{track.slug}.mp3"
        for placed in exam.items.all():
            question = placed.question
            answers = list(question.answers.all())
            choices = [a.text for a in answers]
            correct = [a.text for a in answers if a.correct]
            if not question.audio_url:
                continue
            if question.kind in ("choice", "match"):
                if not _safe_choice(correct, choices) or len(correct) != 1:
                    continue
                fmt, inp, item_choices, item_answer = "mc", "choice", choices, [correct[0]]
            elif question.kind in ("gap", "text"):
                if not correct:
                    continue
                fmt, inp, item_choices, item_answer = (
                    ("gap" if question.kind == "gap" else "listening"), "typed", [], correct[:20])
            else:
                continue
            items.append(_item(
                exam.level_id, fmt, inp, question.prompt,
                question.explanation or "Replay the timestamp and compare the recording with the answer.",
                choices=item_choices, answer=item_answer, audio_url=question.audio_url,
                audio_base=base, tags=["listening", *_extras()], source=f"question:{question.pk}"))

    # ---- Vocabulary: meaning multiple choice and spelling from the word bank ----
    entries = list(rows("VocabularyEntry").select_related("level").order_by("pk"))
    for entry in entries:
        term = entry.term.strip()
        definition = entry.definition.strip()
        if not term or not definition:
            continue
        level = entry.level_id
        usage = entry.example or entry.second_example or ""
        explanation = f"{term} ({entry.part_of_speech}) means \u201c{definition}\u201d."
        if usage:
            explanation += f" Example: {usage}"

        blocked = {_compact(term)} | set(exam_import.words(definition)) | set(exam_import.words(entry.synonyms or ""))
        pool = [e for e in entries if _compact(e.term) != _compact(term)]
        same_pos = [e for e in pool if e.part_of_speech == entry.part_of_speech]
        candidates = ([e for e in same_pos if e.level_id == level]
                      + [e for e in same_pos if e.level_id != level]
                      + [e for e in pool if e.level_id == level]
                      + [e for e in pool if e.part_of_speech != entry.part_of_speech])
        distractors, seen = [], {_compact(term)}
        for candidate in candidates:
            key = _compact(candidate.term)
            if key in seen or key in blocked:
                continue
            seen.add(key)
            distractors.append(candidate.term.strip())
            if len(distractors) == 3:
                break
        if len(distractors) == 3:
            rng = _rng("vocab-mc", entry.pk)
            choices = [term, *distractors]
            rng.shuffle(choices)
            items.append(_item(
                level, "mc", "choice", f"Which word means \u201c{definition}\u201d?",
                explanation, choices=choices, answer=[term],
                tags=["vocabulary", *_extras()], source=f"vocab:{entry.pk}"))

        letters = sum(ch.isalpha() for ch in term)
        noun = "phrase" if " " in term else "word"
        spaces = " Spaces are not counted." if " " in term else ""
        prompt = (f"Spell the {noun} that means \u201c{definition}\u201d. "
                  f"It has {letters} letters.{spaces} It begins with \u201c{term[0]}\u201d.")
        items.append(_item(
            level, "gap", "typed", prompt, f"The word is \u201c{term}\u201d. " + explanation,
            answer=[term], tags=["spelling", "writing", *_extras()], source=f"vocab-spell:{entry.pk}"))

    # ---- Curated functional speaking ----
    for index, row in enumerate(content.SPEAKING, 1):
        choices = [row["answer"], *row["distractors"]]
        if len(set(choices)) != len(choices):
            raise ValueError(f"Duplicate speaking option: {row['prompt']}")
        shuffled = list(choices)
        _rng("speaking", row["prompt"]).shuffle(shuffled)
        items.append(_item(
            row["level"], "mc", "choice", row["prompt"], row["why"], choices=shuffled,
            answer=[row["answer"]], tags=["speaking", *_extras()], source=f"curated:speaking:{index}"))

    # ---- Curated sentence correction and word arrangement ----
    for index, row in enumerate(content.CORRECTIONS, 1):
        prompt = f"Correct this sentence (one error): \u201c{row['wrong']}\u201d"
        items.append(_item(
            row["level"], "correction", "typed", prompt, row["why"], answer=row["answers"],
            tags=["sentence", "writing", *_extras()], source=f"curated:correction:{index}"))
    for index, row in enumerate(content.ARRANGEMENTS, 1):
        words = list(row["words"])
        _rng("arrange", row["answers"][0]).shuffle(words)
        items.append(_item(
            row["level"], "arrange", "typed",
            "Put the words in the correct order to make a sentence. Type the complete sentence.",
            row["why"], choices=words, answer=row["answers"],
            tags=["sentence", "writing", *_extras()], source=f"curated:arrange:{index}"))

    # ---- Curated matching sets ----
    for index, row in enumerate(content.MATCHING, 1):
        parts, options, answers = row["parts"], row["options"], row["answer"]
        if (len(parts) < 2 or len(options) != len(parts) or len(set(options)) != len(options)
                or len(answers) != len(parts) or any(a not in options for a in answers)):
            raise ValueError(f"Bad matching item: {row['prompt']}")
        items.append(_item(
            row["level"], "match", "match", row["prompt"], row["why"], parts=parts,
            choices=options, answer=answers, tags=[row["skill"], *_extras()],
            source=f"curated:matching:{index}"))

    # ---- Curated short-answer items ----
    for index, row in enumerate(content.SHORT_ANSWERS, 1):
        answers = row["answers"]
        if not answers or len(set(answers)) != len(answers):
            raise ValueError(f"Bad short-answer item: {row['prompt']}")
        items.append(_item(
            row["level"], "short", "typed", row["prompt"], row["why"], answer=answers,
            passage=row.get("passage", ""), tags=[row["skill"], *_extras()],
            source=f"curated:short:{index}"))

    # ---- Curated extra listening comprehension on bundled audio ----
    tracks = {t.slug: t for t in rows("ListeningTrack").select_related("exam")}
    for index, row in enumerate(content.LISTENING_EXTRA, 1):
        track = tracks[row["slug"]]
        base = f"/static/listening/{track.slug}.mp3"
        cue = track.cues[row["cue"]]
        audio_url = f"{base}#t={cue['start']}"
        if row["format"] == "mc":
            choices = list(row["options"])
            if row["answer"] not in choices or len(set(choices)) != len(choices):
                raise ValueError(f"Bad listening options: {row['prompt']}")
            fmt, inp, answer = "mc", "choice", [row["answer"]]
        else:
            choices, answer = [], list(row["answers"])
            fmt, inp = "listening", "typed"
        items.append(_item(
            track.exam.level_id, fmt, inp, row["prompt"], row["why"], choices=choices,
            answer=answer, audio_url=audio_url, audio_base=base,
            tags=["listening", *_extras()], source=f"curated:listening:{index}"))

    # ---- Writing: the verified writing assignments as extended tasks ----
    for task in rows("WritingTask").select_related("level").order_by("pk"):
        explanation = (f"Writing task \u201c{task.title}\u201d. Aim for about {task.target} words. "
                       "Plan before you write and leave time to check grammar, spelling and paragraphing. "
                       "This is a local rubric score for practice, not an official IELTS band.")
        items.append(_item(
            task.level_id, "writing", "writing", task.prompt, explanation, points=5,
            rubric={"min_words": task.target, "task": task.title, "slug": task.slug},
            tags=["writing", "mixed"], source=f"writing:{task.pk}"))
    return items


def validate_coverage(items, categories, papers):
    """Raise ValueError if any blueprint cannot be filled with unique questions."""
    problems = []
    for paper in papers:
        base = [m for m in items if paper["category"] in m["tags"]]
        chosen, total = set(), 0
        try:
            caps = (exam_import.level_capacities(base, paper["category"], paper["level"])
                    if paper["category"] in ("level", "mastery") else None)
            plan = exam_import.buckets(paper["category"], paper["level"], paper["size"], caps)
        except ValueError as error:
            problems.append(f"{paper['slug']}: {error}")
            continue
        for bucket in plan:
            pool = [m for m in base if m["fingerprint"] not in chosen
                    and exam_import.eligible(m, paper["category"], bucket, paper["level"])]
            if len(pool) < bucket["need"]:
                problems.append(f"{paper['slug']}: bucket {bucket} needs {bucket['need']}, pool has {len(pool)}")
            else:
                chosen.update(m["fingerprint"] for m in pool[:bucket["need"]])
            total += bucket["need"]
        if total != paper["size"]:
            problems.append(f"{paper['slug']}: blueprint totals {total}, paper size {paper['size']}")
    if problems:
        raise ValueError("Exam center coverage failed:\n" + "\n".join(problems[:20]))


def seed(apps, *, validate=True):
    """Create or update categories, papers and the question bank. Returns stats."""
    def rows(name):
        return apps.get_model("learning", name).objects

    category_rows, paper_rows = exam_import.paper_plan()
    fields = ("title", "description", "icon", "position")
    for row in category_rows:
        rows("ExamCategory").update_or_create(key=row["key"], defaults={f: row[f] for f in fields})
    category_pk = {c.key: c.pk for c in rows("ExamCategory").all()}
    level_pk = {level.code: level.pk for level in rows("CEFRLevel").all()}

    paper_fields = ("title", "size", "duration_minutes", "pass_percent", "description")
    for row in paper_rows:
        if row["category"] not in category_pk:
            raise ValueError(f"Unknown paper category: {row['category']}")
        if row["level"] and row["level"] not in level_pk:
            raise ValueError(f"Unknown paper level: {row['level']}")
        rows("ExamPaper").update_or_create(
            slug=row["slug"], defaults={
                "category_id": category_pk[row["category"]], "level_id": level_pk.get(row["level"]),
                **{f: row[f] for f in paper_fields}})

    raw = bank_items(apps)
    for item in raw:
        item["fingerprint"] = exam_import.fingerprint(item)
    unique, seen = [], set()
    for item in raw:
        if item["fingerprint"] in seen:
            continue
        seen.add(item["fingerprint"])
        unique.append(item)
    if validate:
        validate_coverage(unique, category_rows, paper_rows)

    guides = guide_metadata(rows("Question"))
    created = updated = 0
    for item in unique:
        tags = item["tags"]
        unknown = [t for t in tags if t not in category_pk]
        if unknown:
            raise ValueError(f"Unknown category tags {unknown} on {item['source']}")
        defaults = {
            "level_id": level_pk[item["level"]], "format": item["format"], "input": item["input"],
            "prompt": item["prompt"], "passage": item["passage"], "audio_url": item["audio_url"],
            "audio_base": item["audio_base"], "choices": item["choices"], "parts": item["parts"],
            "answer": item["answer"], "explanation": item["explanation"], "points": item["points"],
            "rubric": item["rubric"], "source": item["source"], "active": True,
        }
        if "grammar" in tags and item["source"].startswith("question:"):
            question_id = int(item["source"].split(":")[1])
            guide = guides[question_id]
            defaults["rubric"] = {"topic": guide[0], "objective": guide[1], "difficulty": item["level"]}
        elif "grammar" in tags and item["source"] in grammar_extras:
            topic, goal = grammar_extras[item["source"]]
            defaults["rubric"] = {"topic": topic, "objective": goal, "difficulty": item["level"]}
        obj = rows("ExamBankQuestion").filter(fingerprint=item["fingerprint"]).first()
        if obj is None:
            obj = rows("ExamBankQuestion").create(fingerprint=item["fingerprint"], **defaults)
            created += 1
        else:
            for field, value in defaults.items():
                setattr(obj, field, value)
            obj.save()
            updated += 1
        existing = set(obj.categories.values_list("key", flat=True))
        missing = [category_pk[t] for t in tags if t not in existing]
        if missing:
            obj.categories.add(*missing)

    # Retire earlier seeded rows that are no longer produced by the seed. They
    # stay in the database so snapshots of past attempts keep their reference,
    # but they are never selected for new papers. Rows without a seeded source
    # prefix (hand-authored in admin) are left untouched.
    retired = 0
    for prefix in ("question:", "vocab:", "vocab-spell:", "curated:", "writing:"):
        retired += rows("ExamBankQuestion").filter(active=True, source__startswith=prefix) \
            .exclude(fingerprint__in=seen).update(active=False)
    return {"categories": len(category_rows), "papers": len(paper_rows),
            "questions": len(unique), "created": created, "updated": updated,
            "retired": retired}
