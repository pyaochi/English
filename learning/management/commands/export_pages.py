"""Build the public, account-free GitHub Pages curriculum from teaching tables."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from learning.catalog import GROUPS
from learning.enrichment import guide_cards, pathway_practice
from learning.models import (Examination, Lesson, ListeningTrack, Question,
                             ReadingPaper, SpeakingLesson, VocabularyEntry, WritingTask)


class Command(BaseCommand):
    help = "Regenerate the static website's public practice material (includes keys)"

    def handle(self, **options):
        root = Path(settings.BASE_DIR)
        rows = []
        questions = {}
        for q in Question.objects.prefetch_related("answers").order_by("pk"):
            answers = list(q.answers.all())
            keys = [a.text for a in answers if a.correct]
            if not keys:
                raise CommandError(f"Missing solution: {q.pk}")
            questions[q.pk] = dict(prompt=q.prompt, passage=q.passage,
                                   choices=[a.text for a in answers] if any(not a.correct for a in answers) else [],
                                   keys=keys, why=q.explanation)

        def items(exam):
            return list(exam.items.order_by("position").values_list("question_id", flat=True))

        lessons = Lesson.objects.select_related("unit__module__course", "guide", "studyset").order_by(
            "unit__module__course__level_id", "unit__module__position", "unit__position", "position", "pk")
        for lesson in lessons:
            pack = getattr(lesson, "studyset", None)
            guide = getattr(lesson, "guide", None)
            if not lesson.published and not (pack and pack.series in ("reading", "listening", "ielts")):
                continue
            module = lesson.unit.module
            row = dict(id="lesson-"+lesson.key, title=lesson.title, skill=lesson.skill,
                       level=module.course.level_id, topic=module.title, concept=lesson.concept,
                       example=lesson.example, task=lesson.task, lesson=lesson.published,
                       kind="Pathway", practice=[], test=[])
            if pack:
                row.update(kind={"course":"Workshop","reading":"Reading","listening":"Listening",
                                 "ielts":"IELTS"}[pack.series], objective=pack.objective,
                           practice=items(pack.practice) if pack.practice_id else [], test=items(pack.test))
                for key in ("rule", "summary", "error", "gloss", "reference"):
                    row[key] = pack.notes.get(key, "")
                if pack.series == "listening":
                    row["audio"] = f"static/listening/workshops/{lesson.key}.wav"
                if pack.series == "ielts":
                    row["topic"] = f"{module.title} · {pack.topic}"
            else:
                for exercise in lesson.exercises.order_by("position"):
                    if exercise.title in ("Guided practice", "Quiz", "Quick check", "Assessment"):
                        row["test" if exercise.title in ("Assessment","Quick check") else "practice"].extend(
                            exercise.questions.order_by("position").values_list("pk", flat=True))
                if guide:
                    row.update(kind="Guide", rule=guide.detail, objective=guide.objective,
                               independent=guide.independent, solution=guide.solution, summary=guide.summary,
                               cards=guide_cards()[lesson.key], example=lesson.example.replace("|", "\n"))
                elif lesson.key in pathway_practice():
                    row["transfer"], row["solution"] = pathway_practice()[lesson.key]
            rows.append(row)
        for exam in Examination.objects.filter(path_key__isnull=False).exclude(path_key="").order_by("pk"):
            if exam.checkpoint_id or exam.kind in ("placement", "mastery"):
                rows.append(dict(id="exam-"+exam.path_key, title=exam.title, level=exam.level_id or "Mixed",
                                 skill="practice", kind="Exam", test=items(exam)))
        for model, kind in ((ReadingPaper, "Reading"), (ListeningTrack, "Listening")):
            for paper in model.objects.select_related("exam").order_by("pk"):
                row = dict(id=kind.lower()+"-"+paper.slug, title=paper.exam.title, level=paper.exam.level_id,
                           skill=kind.lower(), kind=kind, topic=paper.genre, test=items(paper.exam))
                if kind == "Reading":
                    row["example"] = paper.passage
                else:
                    row.update(audio=f"static/listening/{paper.slug}.mp3", concept=paper.strategy,
                               example="\n".join(f"{c['speaker']}: {c['text']}" for c in paper.cues))
                rows.append(row)
        for model, kind, fields in (
            (WritingTask, "Writing", "lesson prompt template sample vocabulary revision target grammar analysis rubric"),
            (SpeakingLesson, "Speaking", "focus practice examples prompts repeat"),
        ):
            for task in model.objects.order_by("level_id","position"):
                details = {k: getattr(task, k) for k in fields.split()}
                rows.append(dict(id=kind.lower()+"-"+task.slug, title=task.title, level=task.level_id,
                                 skill=kind.lower(), kind=kind, details=details))
        words = list(VocabularyEntry.objects.order_by("term").values(
            "level_id","term","part_of_speech","definition","example","pronunciation","ipa",
            "synonyms","antonyms","usage","second_example","related_forms","collocations","mistake"))
        american = set(VocabularyEntry.objects.filter(
            collections__slug__startswith="plus-lexicon-").values_list("term",flat=True))
        for word in words:
            if word["term"] in american:
                word["us"] = True
        if len({r["id"] for r in rows}) != len(rows):
            raise CommandError("Duplicate page ID")
        used = set()
        for row in rows:
            if row.get("audio") and not (root / row["audio"]).is_file():
                raise CommandError(row["audio"])
            if not row.get("test") and not row.get("details"):
                raise CommandError(f"No questions for {row['id']}")
            used.update(row.get("practice", []))
            used.update(row.get("test", []))
        data = dict(groups=GROUPS, rows=rows, questions={i: questions[i] for i in sorted(used)}, words=words)
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        (root/"static"/"pages-data.js").write_text("window.EnglishCourse="+text+";\n",encoding="utf8")
        self.stdout.write(f"{len(rows)} activities; {len(used)} questions; {len(words)} words")
