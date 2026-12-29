"""Versioned, offline content import. A batch is committed only after read-back."""
from hashlib import sha256
import json
from pathlib import Path
import re

from django.db import transaction
from django.utils.text import slugify

from .models import (Answer, Course, ExamBankQuestion, ExamCategory, Examination, ExamQuestion,
                     Exercise, Lesson, Module, Question, StudySet, Unit, VocabularyEntry,
                     WordCollection, WritingTask, SpeakingLesson, GrammarGuide, ReadingPaper, ListeningTrack)
from .models.curriculum import LEVELS

ROOT = Path(__file__).parent / "content" / "plus"
NOTE_KEYS = ("rule","error","summary","source","gloss","track","collection","reference")


def lessons(path):
    for block in path.read_text(encoding="utf8").strip().split("\n\n"):
        head, objective, intro, rule, examples, error, task, summary, *rows = block.splitlines()
        code, module, title, *skill = head.split("|")
        extra = {}
        if rows and rows[0].startswith("@reference "):
            reference = rows.pop(0).removeprefix("@reference ").strip()
            if not reference or reference not in intro + "\n" + rule:
                raise ValueError(f"Missing reading reference for {code}")
            extra["reference"] = reference
        if len(skill) > 1:
            _, collection = skill
            if not collection.startswith("plus-") or slugify(collection) != collection:
                raise ValueError(f"Invalid vocabulary collection for {code}")
            extra["collection"] = collection
        questions = []
        for line in rows:
            prompt, why = line.split("|")
            match = re.search(r"\[([^\]]+)\]", prompt)
            if not match or prompt.count("[") != 1 or prompt.count("]") != 1:
                raise ValueError(line)
            options = match[1].split("/")
            text = prompt[:match.start()] + "___" + prompt[match.end():]
            questions.append([text, options, why])
        yield dict(key="plus-"+code, level=path.stem.split("-")[0], topic=title, title=title, module=module,
                   skill=skill[0] if skill else "grammar", series="course", objective=objective, intro=intro, rule=rule,
                   examples=examples.split("|"), error=error, task=task, summary=summary,
                   questions=questions, **extra)


def norm(value):
    return " ".join(value.casefold().split())


def check_distinct(series, rows):
    """Compare new packs with installed records, allowing a replay of the same key."""
    if not rows:
        return
    owners = {}

    def remember(kind, text, owner):
        identity = kind, norm(text)
        if not identity[1] or owners.setdefault(identity, owner) != owner:
            raise ValueError(f"Duplicate or empty {kind}: {owner} / {owners.get(identity)}")

    if series in ("course","reading","listening","ielts"):
        for key, title, example, stored_series in StudySet.objects.values_list(
                "lesson__key","lesson__title","lesson__example","series"):
            remember("title", title, key)
            if stored_series != "course":
                remember("passage", example, key)
        for pk, passage in ReadingPaper.objects.values_list("pk","passage"):
            remember("passage",passage,f"reading:{pk}")
        for pk, cues in ListeningTrack.objects.values_list("pk","cues"):
            remember("passage"," ".join(cue["text"] for cue in cues),f"listening:{pk}")
        other_examples = {norm(text) for text in Lesson.objects.exclude(
            studyset__series__in=["reading","listening","ielts"]).values_list("example",flat=True)}
        for row in rows:
            remember("title",row["title"],row["key"])
            if "text" in row:
                if norm(row["text"]) in other_examples:
                    raise ValueError(f"Repeated lesson example: {row['key']}")
                remember("passage",row["text"],row["key"])
    elif series == "speaking":
        def register(key, title, prompts):
            remember("speaking title", title, key)
            for turn in prompts:
                remember("speaking prompt", turn["question"], key)

        for slug, title, prompts in SpeakingLesson.objects.values_list("slug", "title", "prompts"):
            register(slug, title, prompts)
        for row in rows:
            register(row["key"], row["fields"]["title"], row["fields"]["prompts"])
    elif series == "writing":
        for slug, prompt in WritingTask.objects.values_list("slug","prompt"):
            remember("writing prompt",prompt,slug)
        for row in rows:
            remember("writing prompt",row["fields"]["prompt"],row["key"])
    elif series == "words":
        for term, example, second in VocabularyEntry.objects.exclude(related_forms="").values_list(
                "term","example","second_example"):
            remember("example",example,term)
            remember("example",second,term)
        for row in rows:
            for field in ("example","second_example"):
                remember("example",row["fields"][field],row["key"])


def validate(data, seen):
    key = data["key"]
    if not (key.startswith("plus-") and slugify(key)==key and len(key)<=50 and data["level"] in LEVELS):
        raise ValueError(key)
    if any(not data.get(k) for k in ("topic","intro","title","objective","task","questions","module")):
        raise ValueError(key)
    if data["series"] == "course":
        if len(data["questions"]) != 15 or len(data["examples"]) < 2 or not all(
                data.get(k) for k in ("rule","error","summary")):
            raise ValueError(key)
    elif len(data["questions"]) < 2 or not data["text"]:
        raise ValueError(key)
    for prompt, options, why in data["questions"]:
        identity = norm(prompt)
        if identity in seen or not identity or len(why.split()) < 4 or len(options)<2 or \
                len(set(x.strip() for x in options if x.strip())) != len(options):
            raise ValueError(f"{key}: {prompt} / {why}")
        seen.add(identity)
        if data.get("source") and options[0] not in data["text"]:
            raise ValueError(f"Missing evidence: {key}: {options[0]}")


def build_exam(lesson, level, rows, stage, topic, bank, objective):
    exam = Examination.objects.create(title=f"{lesson.title} · {stage}", level_id=level,
                                     kind="quiz" if stage=="Practice" else "assessment")
    exercise = Exercise.objects.create(lesson=lesson, title=stage, instructions="Choose one answer.",
                                       position=1 if stage=="Practice" else 2)
    questions = Question.objects.bulk_create([
        Question(exercise=exercise, position=i, prompt=text, kind="choice", explanation=why)
        for i,(text,_,why) in enumerate(rows,1)])
    Answer.objects.bulk_create([
        Answer(question=q, text=text, position=j, correct=j==1)
        for q,(_,options,_) in zip(questions,rows) for j,text in enumerate(options,1)])
    ExamQuestion.objects.bulk_create([
        ExamQuestion(exam=exam,question=q,position=q.position,section=topic[:60]) for q in questions])
    if bank:
        category = ExamCategory.objects.get(key="grammar")
        for q, (prompt, options, why) in zip(questions,rows):
            record = ExamBankQuestion.objects.create(
                level_id=level, format="mc", input="choice", prompt=prompt, choices=options,
                answer=options[:1], explanation=why, points=1, source=f"plus:{q.pk}",
                rubric={"topic":topic,"difficulty":level,"lesson":lesson.key,"objective":objective})
            record.categories.add(category)
    return exam


def verify_study_sets(batch):
    """Check stored keys, options and explanations even when a revision already exists."""
    expected = {row["key"]:row for row in batch}
    sets = StudySet.objects.filter(lesson__key__in=expected).select_related(
        "lesson__unit__module__course", "test", "practice").prefetch_related(
            "practice__items__question__answers", "test__items__question__answers")
    for study in sets:
        lesson = study.lesson
        row = expected.pop(lesson.key)
        actual = []
        if (study.series != row["series"] or study.objective != row["objective"]
                or study.topic != row["topic"] or lesson.skill != row["skill"]
                or lesson.unit.module.title != row["module"]
                or lesson.published != (row["series"]=="course")
                or study.notes != {k:row[k] for k in NOTE_KEYS if k in row}
                or lesson.unit.module.course.level_id != row["level"] or lesson.title != row["title"]
                or lesson.example != ("\n".join(row.get("examples",[])) or row.get("text"))
                or lesson.concept != row["intro"] or lesson.task != row["task"]
                or bool(study.practice_id) != (row["series"]=="course")):
            raise ValueError(f"Stored lesson mismatch: {lesson.key}")
        for exam in (study.practice,study.test):
            if not exam:
                continue
            items = list(exam.items.all())
            if exam.level_id!=row["level"] or (exam==study.practice and len(items)!=5):
                raise ValueError(f"Assessment mismatch: {lesson.key}")
            for item in items:
                q = item.question
                answers = list(q.answers.all())
                if [a.correct for a in answers] != [True]+[False]*(len(answers)-1):
                    raise ValueError(f"Invalid stored answer key: {q.pk}")
                actual.append([q.prompt,[a.text for a in answers],q.explanation])
        if actual!=row["questions"]:
            raise ValueError(f"Stored question mismatch: {lesson.key}")
    if expected:
        raise ValueError(f"Missing study sets: {sorted(expected)}")


def insert(row):
    level, series, key = row["level"], row["series"], row["key"]
    revision = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
    existing = StudySet.objects.filter(lesson__key=key).first()
    if existing:
        if existing.revision != revision:
            raise ValueError(f"{key} changed. Version the key to preserve historical answers.")
        return 0
    course, _ = Course.objects.get_or_create(slug=f"plus-{series}-{level.lower()}",
        defaults=dict(level_id=level,position=10+["course","reading","listening","ielts"].index(series),
                      title=f"{level} · {series.title()} workshops"))
    module = course.modules.filter(title=row["module"]).first()
    if not module:
        module = Module.objects.create(course=course,title=row["module"],position=course.modules.count()+1)
    unit, _ = Unit.objects.get_or_create(module=module,position=1,defaults={"title":row["module"]+" in use"})
    lesson = Lesson.objects.create(key=key,title=row["title"],unit=unit,skill=row["skill"],
        concept=row["intro"], example="\n".join(row.get("examples",[])) or row.get("text"),
        task=row["task"], position=unit.lessons.count()+1,published=series=="course")
    rows = row["questions"]
    bank = series=="course" and lesson.skill=="grammar"
    practice = None
    if series=="course":
        practice = build_exam(lesson,level,rows[:5],"Practice",row["topic"],bank,row["objective"])
        rows = rows[5:]
    test = build_exam(lesson,level,rows,"Assessment",row["topic"],bank,row["objective"])
    StudySet.objects.create(lesson=lesson,series=series,topic=row["topic"],objective=row["objective"],
        practice=practice,test=test,revision=revision,
        notes={k:row[k] for k in NOTE_KEYS if k in row})
    return 1


WORD_FIELDS = ("part_of_speech", "ipa", "pronunciation", "definition", "example",
               "second_example", "synonyms", "antonyms", "usage", "related_forms",
               "collocations", "mistake")


def word_pack(path, level):
    for block in path.read_text(encoding="utf8").strip().split("\n\n"):
        header, *lines = block.splitlines()
        category, topic = header.split("|")
        for line in lines:
            term, *values = line.split("|")
            fields = dict(zip(WORD_FIELDS, values, strict=True))
            if fields["example"].count("~") != 1:
                raise ValueError(f"Missing cloze position: {term}")
            fields["example"] = fields["example"].replace("~", term)
            yield dict(key=term, level=level, topic=topic, category=category, fields=fields)


def grammar_pack(level, dry):
    from .exam_seed import guide_metadata, grammar_extras
    category = ExamCategory.objects.get(key="grammar")
    guides = guide_metadata(Question.objects)
    studies = {pk: (title, goal) for pk, title, goal in Question.objects.filter(
        exercise__lesson__studyset__series="course").values_list(
            "pk", "exercise__lesson__title", "exercise__lesson__studyset__objective")}
    updates = []
    for question in category.questions.filter(active=True, level_id=level):
        prefix, _, key = question.source.partition(":")
        if prefix in ("question", "plus"):
            topic, goal = (guides if prefix == "question" else studies)[int(key)]
        elif question.source in grammar_extras:
            topic, goal = grammar_extras[question.source]
        else:
            continue
        metadata = dict(question.rubric, topic=topic, objective=goal, difficulty=level)
        if metadata != question.rubric:
            question.rubric = metadata
            updates.append(question)
    ExamBankQuestion.objects.bulk_update(updates, ["rubric"])
    total = added = 0
    seen = set()
    for line in (ROOT/"grammar.txt").read_text(encoding="utf8").splitlines():
        if not line or not line.startswith(level+"|"):
            continue
        _, code, fmt, topic, goal, prompt, answer, why = line.split("|")
        source = f"grammar-pack:{level}:{code}"
        if source in seen or not goal or len(why.split()) < 5:
            raise ValueError(source)
        seen.add(source)
        options = []
        parts = []
        answers = answer.split("~")
        if fmt == "tf":
            options = ["True", "False"]
        elif fmt == "arrange":
            options = answer.rstrip(".?!").split()
        elif fmt == "match":
            pairs = [pair.split("=>") for pair in answers]
            if any(len(pair)!=2 for pair in pairs) or len(pairs)<3:
                raise ValueError(source)
            parts, answers = map(list,zip(*pairs))
            options = list(answers)
        defaults = dict(level_id=level, format=fmt, prompt=prompt, answer=answers, parts=parts,
                        choices=options, explanation=why, input=ExamBankQuestion.EXPECTED_INPUT[fmt],
                        rubric=dict(topic=topic, objective=goal, difficulty=level))
        if ExamBankQuestion.objects.exclude(source=source).filter(prompt__iexact=prompt).exists():
            raise ValueError(f"Duplicate: {prompt}")
        item, new = ExamBankQuestion.objects.get_or_create(source=source, defaults=defaults)
        if not item.active or any(getattr(item,k)!=v for k,v in defaults.items()):
            raise ValueError(source)
        item.categories.add(category)
        added += new
        total += 1
    if dry:
        transaction.set_rollback(True)
    return total, added


def comprehension(path, series, level):
    for block in path.read_text(encoding="utf8").strip().split("\n\n"):
        header, objective, intro, passage, gloss, task, *items = block.splitlines()
        code, module, title, topic = header.split("|")
        text = passage.replace("\\n", "\n")
        questions = []
        for line in items:
            prompt, choices, evidence, why = line.split("|")
            if not evidence.strip() or evidence not in text or len(why.split()) < 5:
                raise ValueError(f"{code}: check evidence for {prompt}")
            questions.append([prompt, choices.split("~"), f"“{evidence}” — {why}"])
        if not gloss.strip() or len(questions)<3:
            raise ValueError(code)
        yield dict(key=f"plus-{series}-{code}", level=level, module=module, title=title,
                   topic=topic, skill="reading" if series=="ielts" else series, series=series,
                   objective=objective, intro=intro, text=text, gloss=gloss.replace("\\n","\n"),
                   task=task, questions=questions)


def assignments(path, level):
    from .writing_feedback import WORD, local_review
    for block in path.read_text(encoding="utf8").strip().split("\n\n"):
        header, lesson, prompt, outline, vocabulary, grammar, revision, sample, analysis, rubric, keywords = block.splitlines()
        code, number, title, target = header.split("|")
        key = "plus-"+code
        fields = dict(position=int(number), title=title, target=int(target), lesson=lesson,
            prompt=prompt, template=outline.replace("\\n","\n"), vocabulary=vocabulary,
            grammar=grammar, revision=revision, sample=sample.replace("\\n","\n"),
            analysis=analysis, rubric=rubric.split("|"), keywords=keywords)
        task = WritingTask(slug=key, level_id=level, **fields)
        review = local_review(task, task.sample)
        if (not all(fields.values()) or len(set(task.rubric))!=4 or not all(task.rubric)
                or not .8*task.target<=len(WORD.findall(task.sample))<=1.2*task.target
                or review["changes"]):
            raise ValueError(f"{key}: check length, rubric or edits: {review['changes']}")
        yield dict(key=key, level=level, fields=fields)


def conversations(level):
    for path in [ROOT / "speaking.txt", *sorted((ROOT / "speaking").glob(f"{level}-*.txt"))]:
        yield from conversation_pack(path, level)


def conversation_pack(path, level):
    for block in path.read_text(encoding="utf8").strip().split("\n\n"):
        header, focus, practice, samples, *turns = block.splitlines()
        code, slug, position, mode, title = header.split("|")
        if code != level:
            continue
        examples = [pair.split("~") for pair in samples.split("|")]
        prompts = [dict(zip(("question","model","tip"),line.split("|"),strict=True)) for line in turns]
        if (len(prompts)<3 or len(examples)<3 or mode not in ("repeat","talk")
                or any(len(pair)!=2 or not all(pair) for pair in examples)
                or any(not all(p.values()) for p in prompts)):
            raise ValueError(slug)
        yield dict(key="plus-"+slug, level=code, fields=dict(title=title, position=int(position),
            focus=focus, practice=practice, examples=examples, prompts=prompts, repeat=mode=="repeat"))


def records(series, level):
    folder = ROOT/series
    if series=="speaking":
        return list(conversations(level))
    if series=="writing":
        return [row for path in sorted(folder.glob(f"{level}-*.txt")) for row in assignments(path,level)]
    if series in ("reading","listening","ielts"):
        return [row for path in sorted(folder.glob(f"{level}-*.txt"))
                for row in comprehension(path,series,level)]
    if series == "words":
        return [row for path in sorted(folder.glob(f"{level}-*.txt")) for row in word_pack(path, level)]
    if series == "course":
        paths = [folder/f"{level}.txt", *sorted(folder.glob(f"{level}-*.txt"))]
        return [row for path in paths if path.exists() for row in lessons(path)]
    raise ValueError(f"Unknown series: {series}")


def guide_pack(level, check_only=False):
    source = {}
    for line in (ROOT/"guides.txt").read_text(encoding="utf8").splitlines():
        if line.startswith(level+"|"):
            _, code, task, key, recap = line.split("|")
            if code in source or min(len(s.split()) for s in (task,key,recap))<5:
                raise ValueError(f"Check guide supplement: {code}")
            source[code] = task,key,recap
    guides = GrammarGuide.objects.filter(lesson__unit__module__course__level_id=level,
        lesson__published=True).select_related("lesson__unit__module","quiz","assessment").prefetch_related(
        "lesson__exercises__questions__answers","quiz__items","assessment__items")
    changed = []
    for guide in guides:
        lesson = guide.lesson
        entry = source.pop(lesson.key.removeprefix("grammar-"))
        exercises = [list(e.questions.all()) for e in lesson.exercises.all()]
        if ([len(qs) for qs in exercises]!=[2,3,10] or len(lesson.example.split("|"))<2
                or not all((lesson.title, lesson.concept, lesson.task, lesson.unit.title,
                            lesson.unit.module.title, guide.objective, guide.detail, guide.topic))):
            raise ValueError(f"Incomplete lesson: {lesson.key}")
        for exam, questions in zip((guide.quiz,guide.assessment),exercises[1:],strict=True):
            if (exam.level_id!=level or [i.question_id for i in exam.items.all()]!=[q.pk for q in questions]):
                raise ValueError(f"Incorrect assessment alignment: {lesson.key}")
        seen = set()
        for group in exercises:
            for q in group:
                options = list(q.answers.all())
                # Capitals distinguish the answers in spelling and punctuation lessons.
                identity = norm(q.prompt), tuple(sorted(" ".join(a.text.split()) for a in options))
                if (identity in seen or not q.explanation.strip() or sum(a.correct for a in options)!=1
                        or len(options)<2 or len(set(identity[1]))!=len(options)):
                    raise ValueError(f"Invalid practice item: {q.pk}")
                seen.add(identity)
        current = guide.independent,guide.solution,guide.summary
        if current!=entry:
            if check_only or any(current):
                raise ValueError(f"Outdated supplement: {lesson.key}")
            guide.independent,guide.solution,guide.summary = entry
            changed.append(guide)
    if source:
        raise ValueError(f"Unmatched guides: {list(source)}")
    if changed:
        GrammarGuide.objects.bulk_update(changed, ["independent","solution","summary"])
        guide_pack(level, check_only=True)
    return len(guides),len(changed)


@transaction.atomic
def load(series, level, dry=False):
    if series=="guides":
        counts = guide_pack(level)
        if dry:
            transaction.set_rollback(True)
        return counts
    if series == "grammar":
        return grammar_pack(level, dry)
    rows = records(series,level)
    return import_rows(series, level, rows, dry)


@transaction.atomic
def import_rows(series, level, rows, dry=False):
    """Validate and persist a sequence of parsed content records."""
    check_distinct(series, rows)
    seen, keys = set(), set()
    for row in rows:
        if row["level"] != level or row["key"] in keys or row.get("series",series)!=series:
            raise ValueError(row["key"])
        keys.add(row["key"])
        if series == "words":
            term, fields = row["key"], row["fields"]
            if term != norm(term) or not term or not all(fields[k].strip() for k in WORD_FIELDS):
                raise ValueError(f"Incomplete word: {term}")
            for k in ("definition", "example", "second_example"):
                text = norm(fields[k])
                if text in seen:
                    raise ValueError(f"Repeated {k}: {term}")
                seen.add(text)
        elif series in ("writing","speaking"):
            if not all(row.values()):
                raise ValueError(row["key"])
            if series=="speaking":
                for turn in row["fields"]["prompts"]:
                    if norm(turn["question"]) in seen:
                        raise ValueError(turn["question"])
                    seen.add(norm(turn["question"]))
        else:
            validate(row,seen)
    created = 0
    size = {"words": 50, "course": 10, "reading": 10, "writing": 10, "listening": 10, "speaking": 10}.get(series, 20)
    for i in range(0,len(rows),size):
        with transaction.atomic():
            batch = rows[i:i+size]
            if series=="words":
                for row in batch:
                    obj, new = VocabularyEntry.objects.get_or_create(term__iexact=row["key"],
                        defaults=dict(row["fields"],term=row["key"],level_id=level))
                    if obj.level_id != level or any(getattr(obj,k)!=v for k,v in row["fields"].items()):
                        raise ValueError(row["key"])
                    group, _ = WordCollection.objects.get_or_create(slug="plus-"+slugify(row["topic"]),
                        defaults={"name":"Word study · "+row["topic"],"position":100+int(row["category"])})
                    obj.collections.add(group)
                    created += new
                stored = {obj.term:obj for obj in VocabularyEntry.objects.filter(
                    term__in=[r["key"] for r in batch]).prefetch_related("collections")}
                for row in batch:
                    obj = stored.get(row["key"])
                    if (not obj or obj.level_id != level or
                        any(getattr(obj, k) != v for k,v in row["fields"].items()) or
                        "plus-"+slugify(row["topic"]) not in {c.slug for c in obj.collections.all()}):
                        raise ValueError(f"Vocabulary read-back mismatch: {row['key']}")
                count = len(stored)
            elif series in ("writing","speaking"):
                model = WritingTask if series=="writing" else SpeakingLesson
                for row in batch:
                    obj, new = model.objects.get_or_create(slug=row["key"],
                        defaults=dict(row["fields"],level_id=level))
                    others = model.objects.exclude(pk=obj.pk)
                    duplicate = others.filter(sample=obj.sample) if series=="writing" else others.filter(prompts=obj.prompts)
                    if (obj.level_id!=level or any(getattr(obj,k)!=v for k,v in row["fields"].items())
                        or duplicate.exists()):
                        raise ValueError(row["key"])
                    created += new
                stored = {obj.slug: obj for obj in model.objects.filter(slug__in=[r["key"] for r in batch])}
                for row in batch:
                    obj = stored.get(row["key"])
                    if (not obj or obj.level_id != level
                            or any(getattr(obj, k) != v for k, v in row["fields"].items())):
                        raise ValueError(f"Read-back mismatch: {row['key']}")
                count = len(stored)
            else:
                created += sum(insert(row) for row in batch)
                verify_study_sets(batch)
                continue
            if count!=len(batch):
                raise ValueError("Batch verification failed")
    if dry:
        transaction.set_rollback(True)
    return len(rows),created
