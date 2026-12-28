import re
from datetime import datetime

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from .models import WritingTask, WritingEntry
from .models.curriculum import LEVELS
from .writing_feedback import WORD, ai_review, local_review


def guest_entries(request):
    records = request.session.get("writing_entries", [])
    tasks = WritingTask.objects.in_bulk({record["task_id"] for record in records})
    for index, record in reversed(list(enumerate(records, 1))):
        if record["task_id"] in tasks:
            entry = WritingEntry(pk=index, **record)
            entry.task = tasks[entry.task_id]
            entry.created = datetime.fromisoformat(entry.created)
            yield entry


def import_writing(request, user):
    for entry in guest_entries(request):
        entry.pk = None
        entry.user = user
        entry.save()


def entries(request, task=None):
    if request.user.is_authenticated:
        records = WritingEntry.objects.filter(user=request.user).select_related("task")
        return records.filter(task=task) if task else records
    return [e for e in guest_entries(request) if not task or e.task_id == task.pk]


def display(request, template, **values):
    return render(request, "writing/" + template + ".html",
                  {"title": "Writing", "active": "writing", **values})


@require_safe
def center(request):
    tasks = WritingTask.objects.all()
    total = tasks.count()
    query = request.GET.get("q", "").strip()[:100]
    level = request.GET.get("level", "")
    if level:
        tasks = tasks.filter(level_id=level)
    if query:
        tasks = tasks.filter(Q(title__icontains=query) | Q(prompt__icontains=query) | Q(lesson__icontains=query))
    if request.user.is_authenticated:
        versions = entries(request).values_list("task_id", "feedback", "words")
    else:
        versions = [(e.task_id, e.feedback, e.words) for e in entries(request)]
    latest, reviewed = {}, set()
    count = words = 0
    for task_id, feedback, size in versions:
        latest.setdefault(task_id, "Reviewed" if feedback else "Draft")
        if feedback:
            reviewed.add(task_id)
            count += 1
            words += size
    for task in tasks:
        task.status = latest.get(task.pk)
    return display(request, "center", tasks=tasks, levels=LEVELS, level=level, query=query,
                   total=total, reviewed=len(reviewed), count=count, words=words)


@require_safe
def history(request):
    slug = request.GET.get("task")
    task = get_object_or_404(WritingTask, slug=slug) if slug else None
    versions = entries(request, task)
    page = Paginator(versions, 12).get_page(request.GET.get("page"))
    return display(request, "history", page=page, task=task, tasks=WritingTask.objects.all())


@require_http_methods(["GET", "POST"])
def workshop(request, slug):
    task = get_object_or_404(WritingTask, slug=slug)
    versions = entries(request, task)
    available = bool(settings.WRITING_AI_KEY and request.user.is_authenticated)
    error = None
    if request.method == "POST":
        body = request.POST.get("body", "").strip().replace("\r\n", "\n")
        action = request.POST.get("action")
        if action not in ("draft", "review", "ai") or (action == "ai" and not available):
            return HttpResponseBadRequest("Invalid writing action.")
        if len(body) > 12000 or not WORD.search(body) or "\x00" in body:
            error = "Enter some writing, up to 12,000 characters."
        elif action != "draft" and any(tag in body for tag in re.findall(r"\[[^\]]+\]", task.template)):
            error = "Replace the template prompts with your own writing before review."
        else:
            feedback = {} if action == "draft" else local_review(task, body)
            if action == "ai":
                if cache.add(f"writing-ai-{request.user.pk}", True, timeout=30):
                    opinion = ai_review(task, body)
                    if opinion:
                        feedback["ai"] = opinion
                    else:
                        messages.warning(request, "AI feedback was unavailable. Your local review is saved.")
                else:
                    messages.info(request, "AI requests are limited to one every 30 seconds. Your local review is saved.")
            record = dict(task_id=task.pk, words=len(WORD.findall(body)), body=body,
                          created=timezone.now(), feedback=feedback)
            if request.user.is_authenticated:
                pk = WritingEntry.objects.create(user=request.user, **record).pk
            else:
                record["created"] = record["created"].isoformat()
                saved = request.session.get("writing_entries", []) + [record]
                request.session["writing_entries"] = saved
                pk = len(saved)
            return redirect("writing-entry", pk=pk)
    else:
        latest = next(iter(versions[:1]), None)
        body = latest.body if latest else ""
        if request.GET.get("version"):
            original = owned(request, request.GET["version"])
            if original.task_id != task.pk:
                raise Http404
            body = original.body
    return display(request, "workshop", task=task, body=body, error=error, available=available,
                   versions=versions[:4])


def owned(request, pk):
    if not str(pk).isdecimal() or len(str(pk)) > 18:
        raise Http404
    if request.user.is_authenticated:
        return get_object_or_404(entries(request), pk=pk)
    for entry in guest_entries(request):
        if entry.pk == int(pk):
            return entry
    raise Http404


@require_safe
def entry_page(request, pk):
    entry = owned(request, pk)
    previous = None
    if entry.feedback:
        if request.user.is_authenticated:
            previous = entries(request, entry.task).filter(pk__lt=pk).exclude(feedback={}).first()
        else:
            previous = next((e for e in entries(request, entry.task) if e.pk < pk and e.feedback), None)
    return display(request, "entry", entry=entry, task=entry.task, previous=previous, report=entry.feedback)
