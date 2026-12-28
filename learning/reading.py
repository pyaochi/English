"""Reading library and evidence-based assessment review."""
from string import ascii_uppercase

from django.db.models import Count, Q
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from .models import ExamResult, ReadingPaper
from .models.curriculum import LEVELS
from .pathway import save_result


SKILLS = {
    "Skimming": ("Read the title, opening and last sentence first. Give the whole text a headline before rereading.",
                 "A report opens with a bridge closure and ends with a reopening date. Its subject is the closure, even if it also names a bus driver."),
    "Scanning": ("Choose a target such as a name, time or direction. Move your eyes quickly to it, then check the words around it.",
                 "In “Doors open at six; music starts at seven”, scan for starts before picking a time."),
    "Main ideas": ("Ask what most sentences help explain. Check whether your answer covers the beginning, middle and end.",
                   "A paragraph about feeding, walking and washing a puppy is about caring for it. Feeding alone is too narrow."),
    "Supporting details": ("Find the sentence that backs the claim. Check quantities, subjects and time expressions against the question.",
                           "“Twenty entered; twelve finished” supports twelve finishers. Twenty counts a different group."),
    "Context clues": ("Look for definitions, examples, contrasts and results near an unfamiliar word. Substitute your guess and reread.",
                      "“Unlike the crowded hall, the courtyard was deserted.” Unlike signals contrast, so deserted suggests empty."),
    "Inference": ("Combine specific clues with a small logical step. Reject explanations that need an extra event you cannot find.",
                  "A rider folds a wet umbrella and shakes drops from her coat. Recent rain is plausible; a flood needs more evidence."),
    "Conclusions": ("Bring the strongest findings together. Keep the scope of your conclusion within the people, period and conditions studied.",
                    "If six of ten visitors return, most of those ten returned. The figures cannot predict every visitor’s behaviour."),
    "Author’s purpose": ("Ask what the writer wants the audience to know, feel or do. Then ask how an example serves that goal.",
                         "A leaflet lists fire risks and ends with a request to test alarms. Its examples support a call to action."),
    "Tone": ("Notice loaded words, understatement and mismatches between praise and reality. Check whether the attitude shifts.",
             "“A splendid shortcut: only three extra miles.” The extra distance makes the praise ironic."),
    "Critical reading": ("Separate observations from interpretations. Look for missing comparisons, alternative causes and groups left out.",
                         "Higher sales after a redesign could also reflect a holiday rush. Compare similar weeks before attributing the change."),
}
FORMATS = {"tf": "True or false", "fact": "True / False / Not Given", "view": "Yes / No / Not Given",
           "mc": "Multiple choice", "heading": "Matching headings", "info": "Matching information",
           "gap": "Sentence completion", "summary": "Summary completion", "short": "Short answer"}
JUDGEMENTS = {
    "True": "The passage supports the statement.",
    "False": "The passage contradicts the statement.",
    "Yes": "The speaker or writer agrees with the claim.",
    "No": "The speaker or writer expresses the opposite view.",
    "Not Given": "The text leaves this point unresolved.",
}
REJECTIONS = {
    "True": "The text would have to confirm this fact.",
    "False": "The text would have to establish the opposite fact.",
    "Yes": "The writer or speaker would have to endorse this view.",
    "No": "The writer or speaker would have to express the opposite view.",
    "Not Given": "The passage supplies enough evidence to decide.",
}


def history(request, skill="reading"):
    key = f"{skill}_exam"
    relation = {"reading": "reading_paper", "listening": "listening_track"}[skill]
    if request.user.is_authenticated:
        return ExamResult.objects.filter(
            attempt__user=request.user, **{f"attempt__exam__{relation}__isnull": False}
        ).order_by("-pk").values_list("attempt__exam_id", "pk", "score")
    return [(r[key], i, r["score"]) for i, r in
            reversed(list(enumerate(request.session.get("assessments", []), 1))) if key in r]


@require_safe
def center(request):
    level = request.GET.get("level", "")
    length = request.GET.get("length", "")
    query = request.GET.get("q", "").strip()[:100]
    papers = ReadingPaper.objects.select_related("exam").annotate(
        size=Count("exam__items")).order_by("exam__level_id", "size")
    total = papers.count()
    if level:
        papers = papers.filter(exam__level_id=level)
    if length:
        papers = papers.filter(length=length)
    if query:
        papers = papers.filter(Q(exam__title__icontains=query) | Q(genre__icontains=query)
                               | Q(passage__icontains=query) | Q(skill__icontains=query))
    scores = {}
    for exam, _, score in history(request):
        scores[exam] = max(scores.get(exam, 0), score)
    for paper in papers:
        paper.best = scores.get(paper.exam_id)
    return render(request, "reading/center.html", {
        "title": "Reading", "active": "reading", "papers": papers, "levels": LEVELS,
        "skills": SKILLS, "query": query, "length": length, "level": level,
        "lengths": ("short", "medium", "long"), "total": total, "attempted": len(scores),
    })


def normalize(value):
    return " ".join(value.casefold().replace("’", "'").split()).rstrip(".?!,")


def prepare(item, formats=FORMATS):
    item.label = formats[item.section]
    item.typed = item.question.kind in ("text", "gap")
    item.options = list(item.question.answers.all())
    correct = [a.text for a in item.options if a.correct]
    item.key = " / ".join(correct)
    item.limit = max(len(value.split()) for value in correct)
    item.judgement = item.section in ("fact", "tf", "view")
    if item.judgement:
        for option in item.options:
            option.match_text = (JUDGEMENTS[option.text] if option.correct
                                 else REJECTIONS[option.text] + " " + JUDGEMENTS[item.key])


@transaction.atomic
def grade(request, exam, items, skill="reading"):
    written, answers = {}, []
    for item in items:
        name = str(item.pk)
        value = request.POST.get(name, "").strip()
        item.value = value
        if not value or len(value) > 150 or len(request.POST.getlist(name)) != 1:
            continue
        if item.typed:
            written[name] = value
            correct = any(a.correct and normalize(a.text) == normalize(value) for a in item.options)
            answers.append((item.pk, None, int(correct)))
        else:
            option = next((a for a in item.options if str(a.pk) == value), None)
            if option:
                answers.append((item.pk, option.pk, int(option.correct)))
    if len(answers) != len(items):
        return None
    record = {f"{skill}_exam": exam.pk, "answers": answers, "written": written,
              "score": sum(row[2] for row in answers), "key": None, "cleared": None,
              "feedback": f"{skill.title()} comprehension · {exam.title}", "stamp": timezone.now().isoformat()}
    from .game import exam_feedback
    exam_feedback(request, exam, items, record)
    if request.user.is_authenticated:
        return save_result(request.user, record).pk
    records = request.session.get("assessments", []) + [record]
    request.session["assessments"] = records
    return len(records)


def review(request, exam, result_id, items, skill="reading"):
    if request.user.is_authenticated:
        result = get_object_or_404(ExamResult, attempt__user=request.user, attempt__exam=exam, pk=result_id)
        responses = {r.item_id: (r.answer_id, r.text, r.points) for r in result.attempt.responses.all()}
    else:
        records = request.session.get("assessments", [])
        if not 1 <= result_id <= len(records):
            raise Http404
        record = records[result_id - 1]
        if record.get(f"{skill}_exam") != exam.pk:
            raise Http404
        responses = {pk: (answer, record["written"].get(str(pk), ""), points)
                     for pk, answer, points in record["answers"]}
    for item in items:
        answer, text, item.correct = responses[item.pk]
        item.response = text or next(a.text for a in item.options if a.pk == answer)
    return sum(i.correct for i in items)


@require_http_methods(["GET", "POST"])
def paper_page(request, slug, result_id=None):
    paper = get_object_or_404(ReadingPaper.objects.select_related("exam"), slug=slug)
    items = list(paper.exam.items.select_related("question").prefetch_related("question__answers"))
    if not items:
        raise Http404
    for item in items:
        prepare(item)
    score, error = None, None
    if result_id is not None:
        score = review(request, paper.exam, result_id, items)
    elif request.method == "POST":
        result_id = grade(request, paper.exam, items)
        if result_id:
            return redirect("reading-review", slug=slug, result_id=result_id)
        error = "Give one valid response to each question. Written answers can contain up to 150 characters."
    attempts = [(pk, mark) for exam, pk, mark in history(request) if exam == paper.exam_id]
    return render(request, "reading/paper.html", {
        "title": paper.exam.title, "active": "reading", "paper": paper, "items": items,
        "paragraphs": list(zip(ascii_uppercase, paper.passage.split("\n\n"))),
        "tip": SKILLS[paper.skill], "score": score, "error": error, "attempts": attempts[:5],
    })
