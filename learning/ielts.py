"""Independent IELTS practice. Keep v1 keys stable for saved versions."""
from types import SimpleNamespace

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods, require_safe

from .catalog import BY_KEY
from .content.ielts_v1.listening import LISTENING
from .content.ielts_v1.reading import ACADEMIC, GENERAL
from .content.ielts_v1.production import CHARTS, LETTERS, ESSAYS, SPEAKING, SAMPLES
from .dashboard import results
from .models import IELTSPractice, ListeningTrack
from .writing_feedback import local_review, WORD

TRACKS = {"academic": "Academic", "general": "General Training"}
GUIDES = {
    "listening": (
        "Four parts · about 30 minutes in the test",
        "Preview the gaps before each recording. Predict a noun after ‘a’, a number before ‘days’. Listen once before replaying for study.",
        "Follow corrections to the speaker’s final choice. On a plan, face the stated direction before interpreting left or right. Move on after a missed answer.",
        "‘Including the tutors’ changes a capacity calculation. Check plural endings and avoid repeating units already printed beside a gap."),
    "reading": (
        "Three sections · 60 minutes including answer transfer",
        "Skim for paragraph purpose, then scan for names, numbers and paraphrases. Try 15, 20 and 25 minutes; leave checking time within each block.",
        "Match headings to the central idea and information to a specific detail. True/False tests facts; Yes/No tests the writer’s view. Choose Not Given when neither side is established.",
        "‘Some’ cannot establish ‘all’. For completions, copy the precise words, check singular or plural and read the finished sentence aloud."),
    "writing": (
        "Two tasks · 60 minutes",
        "Allow 20 minutes for Task 1 (at least 150 words) and 40 for Task 2 (at least 250). Task 2 carries twice the weight. Use connected paragraphs.",
        "For an essay, spend five minutes planning, thirty drafting and five checking. State your position where required. Build each paragraph around one claim, its mechanism and an example. Conclude by answering the question.",
        "Prefer precise collocations such as ‘reduce congestion’. Write ‘although fares fell, demand rose’ without adding ‘but’. Check articles, agreement and sentence boundaries."),
    "speaking": (
        "Three parts · 11–14 minutes",
        "Part 1 lasts 4–5 minutes. In Part 2 take one minute to plan, speak for 1–2 minutes and expect brief follow-up questions. Part 3 takes 4–5 minutes.",
        "Record a spontaneous answer. Replay once for meaning and once for stress, pauses and sounds. Try stressing different words in ‘I only borrowed it’ and notice how the emphasis shifts.",
        "If a word escapes you, describe its function. Avoid memorised openings. Use ‘might have’ for past possibilities and ‘would’ for hypothetical outcomes."),
}


def activities(track, skill):
    if skill in ("listening", "reading"):
        sections = LISTENING if skill == "listening" else (ACADEMIC if track == "academic" else GENERAL)
        return [dict(key=skill, title="40-question practice", group="All sections",
                     minutes=30 if skill == "listening" else 60, sections=sections)]
    if skill == "writing":
        return [dict(key=key, title=title, group=f"Task {task}", prompts=[prompt], tip=tip,
                     example=example, target=150 if task == 1 else 250, minutes=20 if task == 1 else 40,
                     visual=task == 1 and track == "academic")
                for task, rows in [(1, CHARTS if track == "academic" else LETTERS), (2, ESSAYS)]
                for key, title, prompt, tip, example in rows]
    return [dict(key=key, title=title, group="Speaking", minutes=minutes, prompts=prompts,
                 tip=tip, example=example) for key, title, minutes, prompts, tip, example in SPEAKING]


def history(request):
    if request.user.is_authenticated:
        return IELTSPractice.objects.filter(user=request.user)
    return IELTSPractice.objects.filter(user=None, pk__in=request.session.get("ielts_work", []))


def claim(request, user):
    IELTSPractice.objects.filter(user=None, pk__in=request.session.get("ielts_work", [])).update(user=user)


def context(track, skill=None):
    if track not in TRACKS or (skill is not None and skill not in GUIDES):
        raise Http404
    return dict(title="IELTS Preparation", active="ielts", track=track, track_name=TRACKS[track],
                tracks=TRACKS, skill_key=skill, guide=GUIDES.get(skill),
                modules=[(BY_KEY[k], v[0]) for k, v in GUIDES.items()])


@require_safe
def center(request, track="academic", skill=None):
    ctx = context(track, skill)
    catalog = {a["key"]: (k, a) for k in GUIDES for a in activities(track, k)}
    records = history(request).filter(track=track, activity__in=[
        key for key, (k, a) in catalog.items() if not skill or k == skill])
    ctx["work"] = Paginator(records, 8).get_page(request.GET.get("page"))
    for row in ctx["work"]:
        row.skill, activity = catalog[row.activity]
        row.label = activity["title"]
    if skill:
        ctx["activities"] = activities(track, skill)
        ctx["examples"] = SAMPLES.keys()
    else:
        prior = results(request.user).filter(attempt__exam__kind__in=TRACKS.keys())
        ctx["prior"] = Paginator(prior, 10).get_page(request.GET.get("result"))
    return render(request, "ielts/center.html", ctx)


def normalize(value):
    return " ".join(value.casefold().split()).rstrip(".")


def mark(sections, answers):
    rows, number, score = [], 0, 0
    tracks = {x.slug: x for x in ListeningTrack.objects.filter(
        slug__in=[s["track"] for s in sections if "track" in s])}
    for section in sections:
        questions = []
        for item in section["questions"]:
            number += 1
            given = answers.get(str(number), "")
            correct = normalize(given) in map(normalize, item["accepted"])
            score += correct
            questions.append(dict(item, number=number, given=given, correct=correct))
        audio = tracks.get(section.get("track"))
        rows.append(dict(section, questions=questions, cues=audio.cues if audio else []))
    return rows, score


@require_http_methods(["GET", "POST"])
def practice(request, track, skill, key, pk=None):
    ctx = context(track, skill)
    task = next((a for a in activities(track, skill) if a["key"] == key), None)
    if not task:
        raise Http404
    entry = None
    if pk is not None:
        entry = history(request).filter(pk=pk, activity=key, track=track).first()
        if not entry:
            raise Http404
    review = bool(entry and not entry.draft)
    answers = entry.answers if entry else {}
    objective = "sections" in task
    if request.method == "POST":
        if review:
            return redirect(request.path)
        count = 40 if objective else len(task["prompts"])
        answers = {str(i): request.POST.get(str(i), "").strip() for i in range(1, count + 1)}
        if not any(answers.values()) or any(len(v) > (100 if objective else 12000) or "\0" in v
                                             for v in answers.values()):
            ctx["error"] = "Enter at least one answer within the length limit."
        else:
            saved = IELTSPractice.objects.create(
                user=request.user if request.user.is_authenticated else None, track=track,
                activity=key, answers=answers, draft=request.POST.get("action") == "draft")
            if not request.user.is_authenticated:
                request.session["ielts_work"] = request.session.get("ielts_work", []) + [saved.pk]
            return redirect("ielts-version", track, skill, key, saved.pk)
    if objective:
        ctx["sections"], ctx["score"] = mark(task["sections"], answers)
    else:
        ctx["fields"] = [(p, answers.get(str(i), "")) for i, p in enumerate(task["prompts"], 1)]
        if review and skill == "writing":
            body = answers["1"]
            ctx["words"] = len(WORD.findall(body))
            if ctx["words"]:
                rubric = SimpleNamespace(slug="ielts", target=task["target"], vocabulary=task["tip"],
                                         keywords=" ".join(WORD.findall(task["prompts"][0].lower())))
                ctx["feedback"] = local_review(rubric, body)
    ctx.update(task=task, review=review, entry=entry, samples=SAMPLES.get(key))
    return render(request, "ielts/practice.html", ctx)
