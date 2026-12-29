"""Read-only checks on the installed material, including grading and audio."""
from collections import Counter
from pathlib import Path
import wave

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from learning.examcenter import grade_objective, normal, snapshot_for
from learning.expansion import LEVELS, records, verify_study_sets, guide_pack, check_distinct
from learning.models import (ExamBankQuestion, ListeningTrack, ReadingPaper, SpeakingLesson,
                             StudySet, VocabularyEntry, WritingTask)


class Command(BaseCommand):
    help = "Verify installed workshops, vocabulary uniqueness, recordings and grammar keys"

    def handle(self, **options):
        seen, formats = {}, Counter()
        bank = ExamBankQuestion.objects.filter(active=True,categories__key="grammar")
        for item in bank.prefetch_related("categories").iterator(chunk_size=100):
            snap = snapshot_for(item, 1, "audit")
            ident = (normal(item.prompt), tuple(sorted(map(normal,item.choices))),
                     tuple(map(normal,item.parts)),normal(item.passage))
            if ident in seen:
                raise CommandError(f"Duplicate items: {item.pk} and {seen[ident]}")
            seen[ident] = item.pk
            if not all(item.rubric.get(k) for k in ("topic","difficulty","objective")):
                raise CommandError(f"Missing grammar metadata: {item.pk}")
            if item.input=="match":
                answer = {f"q1p{i}":snap["choices"].index(v) for i,v in enumerate(item.answer)}
            elif item.input=="choice":
                answer = {"q1":snap["choices"].index(item.answer[0])}
                for i,value in enumerate(snap["choices"]):
                    if value!=item.answer[0] and grade_objective(snap,{"q1":i},1)["is_correct"]:
                        raise CommandError(f"Distractor accepted: {item.pk}")
            else:
                answer = {"q1":item.answer[0]}
            if (not grade_objective(snap,answer,1)["is_correct"]
                    or grade_objective(snap,{},1)["is_correct"]):
                raise CommandError(f"Grading failure: {item.pk}")
            formats[item.format]+=1
        self.stdout.write(f"Grammar: {len(seen)} distinct items · {dict(formats)}")
        enriched = {level:guide_pack(level,check_only=True)[0] for level in LEVELS}
        self.stdout.write(f"Enriched guides: {sum(enriched.values())} {enriched}")
        for series in ("course","reading","listening","ielts"):
            packs = [row for level in LEVELS for row in records(series,level)]
            check_distinct(series,packs)
            for row in packs:
                if row.get("collection") and not VocabularyEntry.objects.filter(
                        collections__slug=row["collection"],level_id=row["level"]).exists():
                    raise CommandError(f"Missing linked vocabulary: {row['key']}")
            for i in range(0,len(packs),20):
                verify_study_sets(packs[i:i+20])
            if StudySet.objects.filter(series=series).count()!=len(packs):
                raise CommandError(f"Untracked {series} records")
            if series=="listening":
                for row in packs:
                    audio = Path(settings.BASE_DIR)/"static/listening/workshops"/(row["key"]+".wav")
                    with wave.open(str(audio)) as stream:
                        frames = stream.getnframes()
                        samples = stream.readframes(frames)
                        if (stream.getsampwidth()!=2 or frames<stream.getframerate()
                                or len(samples)!=frames*stream.getnchannels()*2 or not any(samples)):
                            raise CommandError(f"Check audio: {audio}")
            self.stdout.write(f"{series}: {len(packs)} sets, {sum(len(r['questions']) for r in packs)} questions")
        speaking = [row for level in LEVELS for row in records("speaking", level)]
        check_distinct("speaking", speaking)
        lessons = SpeakingLesson.objects.in_bulk(field_name="slug")
        for row in speaking:
            lesson = lessons.get(row["key"])
            if (not lesson or lesson.level_id != row["level"]
                    or any(getattr(lesson, k) != v for k, v in row["fields"].items())):
                raise CommandError(f"Check speaking activity: {row['key']}")
        terms = list(VocabularyEntry.objects.values_list("term",flat=True))
        if len(set(map(normal,terms)))!=len(terms):
            raise CommandError("Repeated vocabulary term")
        self.stdout.write(f"Vocabulary: {len(terms)} · writing: {WritingTask.objects.count()} · "
                          f"speaking: {SpeakingLesson.objects.count()} · "
                          f"base reading: {ReadingPaper.objects.count()} · base listening: {ListeningTrack.objects.count()}")
