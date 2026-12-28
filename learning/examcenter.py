"""Examination center: timed papers, randomized selection, grading and reports.

Objective formats are graded automatically against an immutable per-attempt
snapshot. Extended writing is scored with a transparent local rubric and is
labelled as provisional practice feedback. Nothing in this module awards CEFR
credit or bypasses the prerequisite checks of the official pathway exams.
"""
import hashlib
import json
import re
from datetime import timedelta
from random import Random
from types import SimpleNamespace
from uuid import UUID

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Max, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from . import exam_import as blueprint
from .game import active as weekly_activity, award, miss, save as save_game, state as game_state
from .models import (
    ExamBankQuestion, ExamCategory, ExamPaper, ExamRun, ExamRunQuestion, ExamRunResponse, Question,
)
from .models.curriculum import LEVELS
from .progress import summary
from .writing_feedback import local_review

ANSWER_KEY = re.compile(r"^q(\d{1,3})(?:p(\d{1,2}))?$")
WORD = re.compile(r"[^\W_]+(?:['\u2019-][^\W_]+)*")
SENTENCE_FORMATS = ("correction", "arrange", "transform")
PLACEMENT_BANDS = ((30, "A1"), (45, "A2"), (60, "B1"), (75, "B2"), (88, "C1"))
SKILL_RANK = {skill: index for index, skill in enumerate(blueprint.SKILL_ORDER)}


# --------------------------------------------------------------------------- text helpers

def normal(value):
    text = str(value)
    for old, new in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                     ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        text = text.replace(old, new)
    text = " ".join(text.split())
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    return text.casefold()


def loose(value):
    return normal(value).strip(" .,!?;:")


def strict(value):
    return normal(value).rstrip(" .!?")


def recommend(percent):
    for limit, code in PLACEMENT_BANDS:
        if percent < limit:
            return code
    return "C2"


# --------------------------------------------------------------------------- selection & snapshots

def bank_metas():
    rows = ExamBankQuestion.objects.filter(active=True).order_by("pk").values_list(
        "pk", "level_id", "format", "categories__key")
    bank = {}
    for pk, level, fmt, category in rows:
        if pk not in bank:
            bank[pk] = {"pk": pk, "level": level, "format": fmt, "tags": set()}
        if category:
            bank[pk]["tags"].add(category)
    return list(bank.values())


def choose_questions(paper, metas=None, rng=None):
    """Return bank metadata for a paper without duplicates, honouring filters."""
    metas = bank_metas() if metas is None else metas
    rng = rng or Random()
    category = paper.category.key
    base = [m for m in metas if category in m["tags"]]
    caps = blueprint.level_capacities(base, category, paper.level_id) if paper.level_id else None
    selected, used = [], set()
    for bucket in blueprint.buckets(category, paper.level_id, paper.size, caps):
        pool = [m for m in base if m["pk"] not in used
                and blueprint.eligible(m, category, bucket, paper.level_id)]
        if len(pool) < bucket["need"]:
            raise ValueError(f"Question bank cannot fill {paper.slug}")
        rng.shuffle(pool)
        if category == "grammar":
            # Cover the available formats before repeating a response task.
            first = {}
            for item in pool:
                first.setdefault(item["format"], item["pk"])
            pool.sort(key=lambda item: item["pk"] != first[item["format"]])
        take = pool[:bucket["need"]]
        used.update(m["pk"] for m in take)
        selected.extend(take)
    return selected


def group_key(row):
    if row.format == "writing":
        return "~writing"
    if row.passage:
        return "reading:" + hashlib.sha1(row.passage.encode("utf8")).hexdigest()[:12]
    if row.audio_base:
        return "listening:" + row.audio_base
    return ""


def order_rows(rows, rng):
    """Keep passages and recordings contiguous; place writing tasks last."""
    def key(row):
        tags = {category.key for category in row.categories.all()}
        skill = blueprint.display_skill(tags)
        rank = len(SKILL_RANK) if row.format == "writing" else SKILL_RANK.get(skill, len(SKILL_RANK))
        return (rank, group_key(row), rng.random())
    return sorted(rows, key=key)


def snapshot_for(row, position, seed):
    choices = list(row.choices or [])
    if row.format in ("mc", "match", "arrange"):
        Random(f"{seed}:{position}").shuffle(choices)
    return {
        "format": row.format, "input": row.input, "prompt": row.prompt, "passage": row.passage,
        "audio_url": row.audio_url, "audio_base": row.audio_base, "choices": choices,
        "parts": list(row.parts or []), "answer": list(row.answer or []), "points": row.points,
        "rubric": row.rubric or {}, "explanation": row.explanation, "level": row.level_id,
        "skill": blueprint.display_skill({c.key for c in row.categories.all()}),
        "source": row.source, "fingerprint": row.fingerprint,
    }


def expected_answer(snapshot):
    fmt = snapshot["format"]
    if snapshot["input"] == "choice":
        return snapshot["answer"][0] if snapshot["answer"] else ""
    if snapshot["input"] == "match":
        return " / ".join(snapshot["answer"])
    answers = snapshot["answer"]
    return answers[0] if answers else ""


# --------------------------------------------------------------------------- grading

def grade_objective(snapshot, payload, position):
    fmt, inp, points = snapshot["format"], snapshot["input"], snapshot["points"]
    details = {}
    if inp == "choice":
        raw = str(payload.get(f"q{position}", "")).strip()
        try:
            index = int(raw)
        except ValueError:
            index = None
        valid = index is not None and 0 <= index < len(snapshot["choices"])
        response = snapshot["choices"][index] if valid else raw[:200]
        correct = valid and snapshot["choices"][index] == snapshot["answer"][0]
    elif inp == "match":
        picks, correct, part_details = [], True, []
        for number, expected in enumerate(snapshot["answer"]):
            raw = str(payload.get(f"q{position}p{number}", "")).strip()
            try:
                index = int(raw)
            except ValueError:
                index = None
            valid = index is not None and 0 <= index < len(snapshot["choices"])
            given = snapshot["choices"][index] if valid else ""
            matched = valid and given == expected
            picks.append(given)
            correct = correct and matched
            label = snapshot["parts"][number] if number < len(snapshot["parts"]) else ""
            part_details.append({"label": label, "given": given, "expected": expected,
                                 "correct": matched})
        response = picks
        details["parts"] = part_details
        correct = correct and bool(picks) and len(picks) == len(snapshot["answer"])
    else:
        raw = payload.get(f"q{position}", "")
        value = raw.strip() if isinstance(raw, str) else ""
        response = value[:2000]
        matcher = strict if fmt in SENTENCE_FORMATS else loose
        correct = bool(value) and value[:600] == value and any(
            matcher(value) == matcher(accepted) for accepted in snapshot["answer"])
        details["accepted"] = list(snapshot["answer"])
    whether = bool(correct)
    return {"response": response, "is_correct": whether, "points": points if whether else 0,
            "details": details}


WRITING_CRITERIA = ("Length target", "Mechanics", "Organisation", "Vocabulary variety",
                    "Sentence development")


def grade_writing(snapshot, text):
    text = text.strip() if isinstance(text, str) else ""
    response = text[:12000]
    rubric = snapshot["rubric"]
    target = int(rubric.get("min_words") or 50)
    task = SimpleNamespace(slug=rubric.get("slug", ""), keywords="", vocabulary="",
                           target=target, level_id=snapshot["level"])
    review = local_review(task, response) if response else {
        "areas": {}, "errors": 0, "changes": [], "sentences": 0, "paragraphs": 0, "different": 0}
    word_count = len(WORD.findall(response))
    criteria = {
        WRITING_CRITERIA[0]: word_count >= target,
        WRITING_CRITERIA[1]: bool(word_count) and review["errors"] == 0,
        WRITING_CRITERIA[2]: review["sentences"] >= 2 and review["paragraphs"] >= (2 if target >= 80 else 1),
        WRITING_CRITERIA[3]: bool(word_count) and review["different"] >= max(5, int(word_count * 0.45)),
        WRITING_CRITERIA[4]: review["sentences"] >= 3 and word_count >= int(target * 0.7),
    }
    passed = sum(criteria.values())
    points = min(snapshot["points"], passed)
    details = {
        "kind": "writing", "words": word_count, "target": target, "errors": review["errors"],
        "sentences": review["sentences"], "paragraphs": review["paragraphs"],
        "criteria": [{"name": name, "met": bool(criteria[name])} for name in WRITING_CRITERIA],
        "areas": review["areas"], "changes": review["changes"],
        "label": "Local rubric \u2014 provisional practice feedback, not a certified band score",
    }
    return {"response": response, "is_correct": passed >= 4, "points": points, "details": details}


def clean_payload(payload):
    if not isinstance(payload, dict) or len(payload) > 500:
        return {}
    cleaned = {}
    for key, value in payload.items():
        key = str(key)
        if not ANSWER_KEY.match(key):
            continue
        if isinstance(value, (int, str)):
            value = str(value).strip()
            if value and len(value) <= 13000:
                cleaned[key] = value
    return cleaned


def form_payload(request):
    return clean_payload({key: value for key, value in request.POST.items() if ANSWER_KEY.match(key)})


def finalize(run, payload, reason="submitted"):
    """Grade and store a run once. Returns (run, newly_submitted)."""
    payload = clean_payload(payload)
    now = timezone.now()
    with transaction.atomic():
        locked = ExamRun.objects.select_for_update().select_related("paper__category").get(pk=run.pk)
        if locked.submitted_at:
            return locked, False
        if reason == "timeout":
            payload = clean_payload(locked.draft)
        items = list(locked.items.all().order_by("position"))
        total = maximum = 0
        for item in items:
            snapshot = item.snapshot
            if snapshot["format"] == "writing":
                graded = grade_writing(snapshot, str(payload.get(f"q{item.position}", "")))
            else:
                graded = grade_objective(snapshot, payload, item.position)
            ExamRunResponse.objects.update_or_create(
                item=item, defaults={"run": locked, "response": graded["response"],
                                     "is_correct": graded["is_correct"], "points": graded["points"],
                                     "details": graded["details"]})
            total += graded["points"]
            maximum += snapshot["points"]
        submitted_at = now if reason == "submitted" else min(now, locked.deadline)
        passed = bool(maximum) and total * 100 >= locked.paper.pass_percent * maximum
        placement = ""
        if locked.paper.category.key == "placement" and maximum:
            placement = recommend(total * 100 / maximum)
        locked.submitted_at = submitted_at
        locked.reason = reason if reason in ("submitted", "timeout") else "submitted"
        locked.score = total
        locked.max_score = maximum
        locked.passed = passed
        locked.placement = placement
        locked.draft = {}
        locked.save()
        return locked, True


def percent(run):
    if not run.max_score:
        return 0
    return round(run.score * 100 / run.max_score)


def record_rewards(request, run):
    """First-pass XP for this paper and mistake cards for re-usable items."""
    if not run.submitted_at:
        return
    game = game_state(request, lock=True)
    request.xp_before = summary(request)[1]
    changed = False
    if run.passed:
        rewards = game.setdefault("rewards", {})
        before = len(rewards)
        award(request, game, f"examcenter:{run.paper_id}",
              f"Exam passed! {run.paper.title}", 15)
        if len(rewards) > before:
            weekly_activity(request, game)
        changed = True
    cards = game.setdefault("cards", {})
    for response in run.responses.select_related("item__bank_question"):
        bank = response.item.bank_question
        if response.points or not bank.source.startswith("question:"):
            continue
        try:
            question = Question.objects.select_related("exercise__lesson").get(
                pk=int(bank.source.split(":", 1)[1]))
        except (ValueError, Question.DoesNotExist):
            continue
        # Only self-contained questions can be retried from the mistake queue.
        if question.kind not in ("choice", "gap", "boolean", "text"):
            continue
        if question.exercise.lesson.skill != "grammar" or str(question.pk) in cards:
            continue
        answer = response.response if isinstance(response.response, str) else " ".join(response.response)
        miss(game, question, answer[:150], None)
        changed = True
    if changed:
        save_game(request, game)


# --------------------------------------------------------------------------- access helpers

def guest_tokens(request):
    tokens = []
    for value in request.session.get("exam_runs", []):
        try:
            tokens.append(UUID(str(value)))
        except ValueError:
            continue
    return tokens


def owned_run(request, token):
    run = get_object_or_404(
        ExamRun.objects.select_related("paper__category", "paper__level"), token=token)
    if run.user_id is not None:
        if not request.user.is_authenticated or run.user_id != request.user.pk:
            raise Http404
    elif run.token not in guest_tokens(request):
        raise Http404
    return run


def runs_for(request):
    if request.user.is_authenticated:
        return ExamRun.objects.filter(user=request.user)
    return ExamRun.objects.filter(user__isnull=True, token__in=guest_tokens(request))


@transaction.atomic
def claim_runs(request, user):
    """Attach this browser's guest exam runs to a newly signed-in account."""
    tokens = guest_tokens(request)
    if tokens:
        ExamRun.objects.filter(user__isnull=True, token__in=tokens).update(user=user)


# --------------------------------------------------------------------------- catalog views

def official_links(category, level=None):
    key = category.key if hasattr(category, "key") else category
    if key == "placement":
        return [("Official placement test", "/assessment/placement/")]
    if key == "module":
        return [("Open the Learning Path checkpoints", "/path/")]
    if key == "mastery" and level:
        return [(f"Official {level} mastery examination (CEFR credit)", f"/assessment/{level.lower()}/")]
    if key == "level" and level:
        return [(f"Official {level} level examination (CEFR credit)", f"/assessment/{level.lower()}/")]
    if key in ("level", "mastery"):
        return [("CEFR levels on the Learning Path", "/path/")]
    return []


def blueprint_rows(paper, metas=None):
    """Readable composition of a paper using live pool sizes."""
    metas = bank_metas() if metas is None else metas
    category = paper.category.key
    base = [m for m in metas if category in m["tags"]]
    caps = blueprint.level_capacities(base, category, paper.level_id) if paper.level_id else None
    rows = []
    for bucket in blueprint.buckets(category, paper.level_id, paper.size, caps):
        if bucket.get("skill"):
            label = bucket["skill"].title()
        elif bucket.get("format") == "writing":
            label = "Extended writing task"
        elif bucket.get("level"):
            label = f"{bucket['level']} questions"
        else:
            label = "Editing and spelling" if category == "writing" else "Questions"
        pool = sum(1 for m in base if blueprint.eligible(m, category, bucket, paper.level_id))
        rows.append({"label": label, "need": bucket["need"], "pool": pool})
    return rows


def paper_attempts(request, paper):
    return runs_for(request).filter(paper=paper, submitted_at__isnull=False).order_by("-submitted_at")


def best_percent(attempts):
    value = attempts.filter(max_score__gt=0).aggregate(
        best=Max(100.0 * F("score") / F("max_score")))["best"]
    return round(value) if value is not None else None


def run_summary(run):
    run.pct = percent(run)
    run.answered = 0
    return run


@require_safe
def center(request):
    categories = list(ExamCategory.objects.annotate(paper_count=Count("papers")).order_by("position"))
    keys = {category.key for category in categories}
    selected = request.GET.get("category", "")
    if selected not in keys:
        selected = ""
    level = request.GET.get("level", "")
    if level not in blueprint.LEVEL_CODES:
        level = ""
    papers = []
    current = None
    if selected:
        current = next(category for category in categories if category.key == selected)
        papers = list(ExamPaper.objects.filter(category=current).select_related("level")
                      .order_by("size", "level_id"))
        if level:
            papers = [paper for paper in papers if paper.level_id == level]
    runs = list(runs_for(request).select_related("paper__category")[:6])
    best = best_percent(runs_for(request).filter(submitted_at__isnull=False))
    return render(request, "examcenter/index.html", {
        "title": "Examination Center", "active": "exams",
        "categories": categories, "selected": selected, "current": current, "papers": papers,
        "level": level, "levels": list(LEVELS),
        "bank_count": ExamBankQuestion.objects.filter(active=True).count(),
        "paper_count": ExamPaper.objects.count(),
        "recent": [run_summary(run) for run in runs], "best": best,
        "attempt_count": runs_for(request).filter(submitted_at__isnull=False).count(),
        "level_categories": ("level", "mastery"),
        "official": (official_links(current, level if level and current.key in ("level", "mastery") else None)
                     if current else []),
    })


@require_safe
def paper_page(request, slug):
    paper = get_object_or_404(ExamPaper.objects.select_related("category", "level"), slug=slug)
    attempts = list(paper_attempts(request, paper)[:8])
    for run in attempts:
        run.pct = percent(run)
    others = list(ExamPaper.objects.filter(category=paper.category, level_id=paper.level_id)
                  .exclude(pk=paper.pk).order_by("size"))
    siblings = list(ExamPaper.objects.filter(category=paper.category).exclude(pk=paper.pk)
                    .select_related("level").order_by("level_id", "size")[:12]) if paper.level_id else []
    return render(request, "examcenter/paper.html", {
        "title": paper.title, "active": "exams", "paper": paper, "category": paper.category,
        "attempts": attempts, "others": others, "siblings": siblings,
        "rows": blueprint_rows(paper), "official": official_links(paper.category, paper.level_id),
        "best": best_percent(paper_attempts(request, paper)),
        "task_count": blueprint.TASK_COUNT.get(paper.category.key, {}).get(paper.size, 0),
    })


@require_POST
def start(request, slug):
    paper = get_object_or_404(ExamPaper.objects.select_related("category"), slug=slug)
    rng = Random()
    try:
        chosen = choose_questions(paper, rng=rng)
        rows = {row.pk: row for row in ExamBankQuestion.objects.filter(
            pk__in=[meta["pk"] for meta in chosen]).prefetch_related("categories")}
        ordered = order_rows([rows[meta["pk"]] for meta in chosen], rng)
    except (ValueError, KeyError):
        raise Http404("This paper cannot be generated from the current question bank.")
    now = timezone.now()
    with transaction.atomic():
        run = ExamRun.objects.create(
            user=request.user if request.user.is_authenticated else None, paper=paper,
            started_at=now, deadline=now + timedelta(minutes=paper.duration_minutes))
        for position, row in enumerate(ordered, 1):
            ExamRunQuestion.objects.create(
                run=run, bank_question=row, position=position,
                snapshot=snapshot_for(row, position, run.token))
    if not request.user.is_authenticated:
        tokens = list(request.session.get("exam_runs", [])) + [str(run.token)]
        request.session["exam_runs"] = tokens[-100:]
    return redirect("examcenter-run", token=run.token)


# --------------------------------------------------------------------------- attempt views

def build_question_rows(items, draft):
    rows = []
    passages, audio = {}, {}
    for item in items:
        snap = item.snapshot
        position = item.position
        row = {"position": position, "snap": snap, "name": f"q{position}",
               "label": blueprint.FORMATS.get(snap["format"], snap["format"]),
               "passage_anchor": None, "audio_anchor": None}
        if snap.get("passage"):
            if snap["passage"] in passages:
                row["passage_anchor"] = passages[snap["passage"]]
            else:
                passages[snap["passage"]] = position
        audio_key = snap.get("audio_base") or (snap.get("audio_url") or "").split("#")[0]
        if audio_key:
            row["recording"] = audio_key
            if audio_key in audio:
                row["audio_anchor"] = audio[audio_key]
            else:
                audio[audio_key] = position
        if snap["input"] == "choice":
            picked = draft.get(f"q{position}", "")
            row["option_rows"] = [
                {"index": index, "text": text, "checked": picked == str(index)}
                for index, text in enumerate(snap["choices"])]
        elif snap["input"] == "match":
            part_rows = []
            for number, label in enumerate(snap["parts"]):
                picked = draft.get(f"q{position}p{number}", "")
                part_rows.append({
                    "label": label, "name": f"q{position}p{number}",
                    "options": [{"index": index, "text": text, "selected": picked == str(index)}
                                for index, text in enumerate(snap["choices"])]})
            row["part_rows"] = part_rows
        else:
            row["text"] = draft.get(f"q{position}", "")
        if snap["format"] == "arrange":
            row["words"] = [{"index": index, "word": word} for index, word in enumerate(snap["choices"])]
        rows.append(row)
    return rows


@require_safe
def run_page(request, token):
    run = owned_run(request, token)
    if run.submitted_at:
        return redirect("examcenter-review", token=run.token)
    now = timezone.now()
    if now >= run.deadline:
        finished, new = finalize(run, run.draft, "timeout")
        if new:
            record_rewards(request, finished)
            messages.info(request, "Time expired. Your saved answers were submitted and graded.")
        return redirect("examcenter-review", token=run.token)
    items = list(run.items.all().order_by("position"))
    remaining = max(0, int((run.deadline - now).total_seconds()))
    return render(request, "examcenter/run.html", {
        "title": run.paper.title, "active": "exams", "run": run, "paper": run.paper,
        "questions": build_question_rows(items, run.draft or {}),
        "question_count": len(items), "remaining": remaining,
        "deadline_iso": run.deadline.isoformat(),
        "autosave_url": reverse("examcenter-autosave", args=[run.token]),
        "submit_url": reverse("examcenter-submit", args=[run.token]),
    })


@require_POST
def autosave(request, token):
    run = owned_run(request, token)
    if run.submitted_at:
        return JsonResponse({"saved": False, "submitted": True})
    if timezone.now() >= run.deadline:
        return JsonResponse({"saved": False, "expired": True})
    try:
        if len(request.body) > 250000:
            return JsonResponse({"saved": False, "error": "too large"}, status=400)
        body = json.loads(request.body.decode("utf8"))
    except (ValueError, RecursionError):
        return JsonResponse({"saved": False, "error": "invalid"}, status=400)
    if not isinstance(body, dict) or not isinstance(body.get("answers"), dict):
        return JsonResponse({"saved": False, "error": "invalid"}, status=400)
    allowed = set()
    for item in run.items.all():
        snap = item.snapshot
        if snap["input"] == "match":
            allowed.update(f"q{item.position}p{number}" for number in range(len(snap["answer"])))
        else:
            allowed.add(f"q{item.position}")
    draft = {key: value for key, value in clean_payload(body["answers"]).items() if key in allowed}
    now = timezone.now()
    # A concurrent submission may have committed while we validated the payload.
    updated = ExamRun.objects.filter(pk=run.pk, submitted_at=None, deadline__gt=now).update(
        draft=draft, updated_at=now)
    if not updated:
        return JsonResponse({"saved": False, "expired": True})
    return JsonResponse({"saved": True, "at": now.isoformat()})


@require_POST
def submit(request, token):
    run = owned_run(request, token)
    if run.submitted_at:
        return redirect("examcenter-review", token=run.token)
    now = timezone.now()
    if now >= run.deadline:
        finished, new = finalize(run, run.draft, "timeout")
        timeout = True
    else:
        finished, new = finalize(run, form_payload(request), "submitted")
        timeout = False
    if new:
        record_rewards(request, finished)
        if timeout:
            messages.info(request, "Time had already expired. Your saved answers were graded.")
        else:
            messages.success(request, "Exam submitted and graded.")
    return redirect("examcenter-review", token=run.token)


def review_rows(run):
    rows = []
    responses = {response.item_id: response for response in
                 run.responses.select_related("item__bank_question")}
    for item in run.items.all().order_by("position"):
        snap = item.snapshot
        response = responses.get(item.pk)
        rows.append({
            "position": item.position, "snap": snap,
            "label": blueprint.FORMATS.get(snap["format"], snap["format"]),
            "skill": snap.get("skill", "").title(),
            "answered": bool(response and response.response not in ("", [], None)),
            "is_correct": bool(response and response.is_correct),
            "points": response.points if response else 0,
            "response": response.response if response else "",
            "given": (" / ".join(str(part) for part in response.response)
                      if response and isinstance(response.response, list) else
                      (response.response if response else "")),
            "details": response.details if response else {},
            "expected": expected_answer(snap),
            "max_points": snap["points"],
            "is_writing": snap["format"] == "writing",
            "audio_url": snap.get("audio_url", ""),
            "passage": snap.get("passage", ""),
        })
    return rows


@require_safe
def review(request, token):
    run = owned_run(request, token)
    if not run.submitted_at:
        return redirect("examcenter-run", token=run.token)
    rows = review_rows(run)
    used = max(0, int((run.submitted_at - run.started_at).total_seconds()))
    retake = ExamPaper.objects.filter(pk=run.paper_id).first()
    return render(request, "examcenter/review.html", {
        "title": f"Review \u00b7 {run.paper.title}", "active": "exams", "run": run, "paper": run.paper,
        "category": run.paper.category, "rows": rows, "pct": percent(run),
        "minutes": used // 60, "seconds": used % 60, "timed_out": run.reason == "timeout",
        "placement_code": run.placement, "retake": retake,
        "official": official_links(run.paper.category, run.paper.level_id),
        "passed": run.passed, "score": run.score, "max_score": run.max_score,
    })


# --------------------------------------------------------------------------- history & report

def filtered_runs(request, query):
    runs = runs_for(request).select_related("paper__category", "paper__level")
    category = query.get("category", "")
    if category in {key for key, *_ in blueprint.CATEGORIES}:
        runs = runs.filter(paper__category__key=category)
    else:
        category = ""
    result = query.get("result", "")
    if result == "passed":
        runs = runs.filter(passed=True)
    elif result == "not-passed":
        runs = runs.filter(passed=False)
    elif result == "unfinished":
        runs = runs.filter(submitted_at__isnull=True)
    return runs, category, result if result in ("passed", "not-passed", "unfinished") else ""


def history(request):
    runs, category, result = filtered_runs(request, request.GET)
    page = Paginator(runs, 12).get_page(request.GET.get("page"))
    for run in page:
        run.pct = percent(run)
    return render(request, "examcenter/history.html", {
        "title": "Exam history", "active": "exams", "page": page, "category": category,
        "result": result, "categories": ExamCategory.objects.order_by("position"),
        "total": page.paginator.count,
    })


def build_report(runs):
    finished = [run for run in runs if run.submitted_at and run.max_score]
    by_category, by_skill, by_format = {}, {}, {}
    for run in finished:
        bucket = by_category.setdefault(run.paper.category.key, {
            "title": run.paper.category.title, "attempts": 0, "points": 0, "possible": 0,
            "best": 0, "passed": 0, "last": run.submitted_at})
        bucket["attempts"] += 1
        bucket["points"] += run.score
        bucket["possible"] += run.max_score
        bucket["best"] = max(bucket["best"], percent(run))
        bucket["passed"] += int(bool(run.passed))
        bucket["last"] = max(bucket["last"], run.submitted_at)
        for response in run.responses.select_related("item"):
            snapshot = response.item.snapshot
            if snapshot["format"] == "writing":
                # Writing is scored on a local rubric, so keep it out of skill accuracy.
                continue
            for store, name in ((by_skill, snapshot.get("skill", "mixed")),
                                (by_format, snapshot["format"])):
                cell = store.setdefault(name, {"attempts": 0, "points": 0, "possible": 0})
                cell["attempts"] += 1
                cell["points"] += response.points
                cell["possible"] += snapshot["points"]
    for group in (by_category, by_skill, by_format):
        for name, cell in group.items():
            cell["pct"] = round(cell["points"] * 100 / cell["possible"]) if cell["possible"] else 0
            cell["label"] = blueprint.FORMATS.get(name, name.replace("_", " ").title())
    weakest = sorted([(name, cell) for name, cell in by_skill.items() if cell["attempts"] >= 3],
                     key=lambda row: (row[1]["pct"], -row[1]["attempts"]))[:4]
    trend = [{"run": run, "pct": percent(run)} for run in finished[:12]]
    total_points = sum(run.score for run in finished)
    total_possible = sum(run.max_score for run in finished)
    return {
        "finished": len(finished),
        "attempts": len(runs),
        "average": round(total_points * 100 / total_possible) if total_possible else None,
        "best": max((percent(run) for run in finished), default=None),
        "pass_rate": round(100 * sum(bool(run.passed) for run in finished) / len(finished)) if finished else None,
        "study_minutes": sum(max(0, int((run.submitted_at - run.started_at).total_seconds() // 60))
                             for run in finished),
        "categories": sorted(by_category.items(), key=lambda row: -row[1]["attempts"]),
        "skills": sorted(by_skill.items(), key=lambda row: row[1]["pct"], reverse=True),
        "formats": sorted(by_format.items(), key=lambda row: row[0]),
        "weakest": weakest,
        "trend": trend,
    }


@require_safe
def report(request):
    runs = list(runs_for(request).select_related("paper__category").order_by("-started_at")[:300])
    data = build_report(runs)
    return render(request, "examcenter/report.html", {
        "title": "Performance report", "active": "exams", **data,
        "format_labels": blueprint.FORMATS,
    })
