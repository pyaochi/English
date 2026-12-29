from django import forms
from django.conf import settings
from django.core.cache import cache
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .catalog import BY_KEY, GROUPS, PAGES, PLANNED, SKILLS
from .models import Bookmark, Conversation, Lesson, PersonalNote
from .dashboard import Preferences, overview, preferences, results, save_preferences
from .progress import LESSON_XP, complete, import_guest, summary
from .pathway import path_page, prepare, published, roadmap, save_result
from .vocabulary import import_words
from .writing import import_writing
from .speaking import import_speaking
from . import game
from .writing_feedback import tutor_response


def shell(request):
    if request.path.startswith("/admin/"):
        return {}
    if hasattr(request, "learning_stats"):
        return request.learning_stats
    done, xp, streak = summary(request)
    play = game.state(request)
    name = (request.user.profile.display_name or request.user.username if request.user.is_authenticated
            else request.session.get("preferences", {}).get("display_name", ""))
    return {"groups": GROUPS, "skills": SKILLS, "done": done, "count": len(done), "student": name,
            "xp": xp, "streak": streak, "lesson_xp": LESSON_XP,
            "rank": xp // 100 + 1, "rank_progress": xp % 100, "rank_left": 100 - xp % 100,
            "hearts_on": play.get("enabled"), "hearts": game.hearts(play)}


@require_safe
def page(request, key="dashboard"):
    if key not in PAGES:
        raise Http404
    context = {"active": key, "title": PAGES[key], "skill": BY_KEY.get(key),
               "planned": PLANNED.get(key)}
    lessons = published()
    if key != "settings":
        stats = shell(request)
        request.learning_stats = stats
        if key == "path":
            return path_page(request, stats)
        context["locked"] = roadmap(request, stats["done"])["locked"]
    if key in ("dashboard", "progress"):
        context.update(overview(request, lessons, stats["done"]))
        if key == "dashboard":
            from .examcenter import runs_for
            from .mock import owned
            context["practice_result"] = runs_for(request).filter(
                submitted_at__isnull=False).select_related("paper").defer("draft").order_by("-submitted_at", "-pk").first()
            context["mock_result"] = owned(request).filter(
                completed__isnull=False).defer("answers", "results").order_by("-completed", "-pk").first()
            return render(request, "dashboard.html", context)
        lessons = Lesson.objects.filter(published=True).select_related("unit__module__course").order_by(
            "unit__module__course__level_id", "unit__module__course__position",
            "unit__module__position", "unit__position", "position")
    if key == "exams":
        history = results(request.user)
        context["history"] = Paginator(history, 10).get_page(request.GET.get("result"))
    if key == "tutor":
        context["tutor_enabled"] = bool(settings.TUTOR_AI_KEY)
        if request.user.is_authenticated:
            context["chats"] = Conversation.objects.filter(user=request.user).order_by("-created_at", "-pk").prefetch_related("messages")[:5]
    if key not in ("dashboard", "settings"):
        if key in BY_KEY:
            lessons = lessons.filter(skill=key)
        if key == "library" and request.user.is_authenticated:
            context["saved"] = request.GET.get("saved") == "1"
            if context["saved"]:
                lessons = Lesson.objects.filter(
                    published=True, bookmark__user=request.user
                ).select_related("guide", "unit__module__course").order_by("-bookmark__created_at")
        collection = Paginator(lessons, 24).get_page(request.GET.get("page"))
        for lesson in collection:
            lesson.icon = BY_KEY[lesson.skill].icon
            if context.get("saved") and hasattr(lesson, "guide"):
                lesson.example = " ".join(lesson.example.split("|"))
        context["collection"] = collection
    return render(request, "page.html", context)


@login_required
@require_POST
def ask_tutor(request):
    question = request.POST.get("question", "").strip()
    if (not settings.TUTOR_AI_KEY or request.POST.get("consent") != "yes"
            or not question or len(question) > 1500 or "\0" in question):
        return HttpResponseBadRequest("Please check your question, consent and tutor configuration.")
    if not cache.add(f"tutor-question:{request.user.pk}", True, 30):
        messages.info(request, "Please wait 30 seconds between questions.")
        return redirect("/tutor/")
    data = tutor_response(settings.TUTOR_AI_KEY, settings.TUTOR_AI_MODEL,
                          'Teach English only. Explain briefly, give an example and a practice question. '
                          'Return JSON with one string field "reply".', {"question": question})
    reply = data.get("reply") if isinstance(data, dict) else None
    if not isinstance(reply, str) or not reply.strip() or len(reply) > 6000 or "\0" in reply:
        messages.error(request, "Tutor unavailable. Your question was not saved. Try again later.")
    else:
        with transaction.atomic():
            chat = Conversation.objects.create(user=request.user, title=question[:100])
            chat.messages.create(role="user", content=question)
            chat.messages.create(role="assistant", content=reply.strip())
        messages.success(request, "Answer saved in your latest conversation.")
    return redirect("/tutor/")


@require_http_methods(["GET", "POST"])
def profile(request):
    form = Preferences(request.POST if request.method == "POST" else None,
                       initial=preferences(request))
    if form.is_valid():
        data = form.cleaned_data
        data["level"] = data["level"].pk if data["level"] else None
        if request.user.is_authenticated:
            with transaction.atomic():
                save_preferences(request.user, data)
        else:
            request.session["preferences"] = data
        messages.success(request, "Profile and daily goal saved.")
        return redirect("home")
    return render(request, "profile.html", {"title": "Student profile", "form": form, "active": "profile"})


class NoteForm(forms.Form):
    body = forms.CharField(max_length=10000, label="Personal note", widget=forms.Textarea(
        attrs={"rows": 4, "placeholder": "Write a reminder or example…"}))


def study_page(request, lesson, form=None, question=None, error=None):
    from .enrichment import pathway_practice
    context = {"active": lesson.skill, "title": lesson.get_skill_display(), "skill": lesson,
               "extra_practice": pathway_practice().get(lesson.key)}
    context.update(question=question or quick_check(lesson), error=error)
    if request.user.is_authenticated:
        owner = {"user": request.user, "lesson": lesson}
        note = PersonalNote.objects.filter(**owner).first()
        context.update(bookmarked=Bookmark.objects.filter(**owner).exists(), note=note,
                       form=form or NoteForm(initial={"body": note.body if note else ""}))
    return render(request, "study.html", context)


def quick_check(lesson):
    exercise = lesson.exercises.filter(title="Quick check").first()
    if exercise:
        q = exercise.questions.filter(position=1).first()
        if q:
            q.practice = exercise.instructions
            return prepare(q)


def blocked(request, lesson):
    request.learning_stats = shell(request)
    if lesson.key in roadmap(request, request.learning_stats["done"])["locked"]:
        messages.info(request, "Complete the previous step or pass a level challenge to unlock this lesson.")
        return redirect("/path/?level=" + lesson.unit.module.course.level_id)


@require_http_methods(["GET", "POST"])
@transaction.atomic
def study(request, key):
    lesson = get_object_or_404(Lesson, key=key, published=True)
    if key.startswith("plus-"):
        return redirect("study-set", key)
    if hasattr(lesson, "guide"):
        return redirect("guide", key=key)
    gate = blocked(request, lesson)
    if gate:
        return gate
    if request.method == "GET":
        return study_page(request, lesson)
    question = quick_check(lesson)
    if not question:
        return study_page(request, lesson)
    play = game.state(request, lock=True)
    if play.get("enabled") and not game.hearts(play):
        messages.info(request, "Restore a heart with a correct review, or turn hearts off.")
        return redirect("quests")
    answer = next((a for a in question.options if request.POST.getlist("answer") == [str(a.pk)]), None)
    if not answer:
        return study_page(request, lesson, question=question, error="Try again. Choose one answer.")
    if not answer.correct:
        game.miss(play, question, answer.text)
        game.change_hearts(play, -1)
        game.save(request, play)
        return study_page(request, lesson, question=question,
                          error="Try again. " + question.explanation)
    request.xp_before = request.learning_stats["xp"]
    if request.user.is_authenticated:
        created = complete(request.user, lesson)
    else:
        progress = request.session.get("progress", {})
        created = key not in progress
        progress.setdefault(key, timezone.now().isoformat())
        request.session["progress"] = progress
    message = f"{lesson.get_skill_display()} complete! +{LESSON_XP} XP"
    if created:
        game.lesson_won(request, play)
        game.save(request, play)
        messages.success(request, message, extra_tags="celebrate")
    else:
        messages.success(request, "Review complete!")
    return redirect("home")


@login_required
@require_POST
def personal(request, key):
    lesson = get_object_or_404(Lesson, key=key, published=True)
    gate = blocked(request, lesson)
    if gate:
        return gate
    owner = {"user": request.user, "lesson": lesson}
    action = request.POST.get("action")
    if hasattr(lesson, "guide") and action not in ("bookmark", "unbookmark"):
        return HttpResponseBadRequest("Invalid bookmark action")
    if action == "bookmark":
        Bookmark.objects.get_or_create(**owner)
    elif action == "unbookmark":
        Bookmark.objects.filter(**owner).delete()
    elif action == "save":
        form = NoteForm(request.POST)
        if not form.is_valid():
            return study_page(request, lesson, form)
        PersonalNote.objects.update_or_create(**owner, defaults=form.cleaned_data)
        messages.success(request, "Note saved.")
    elif action == "delete":
        PersonalNote.objects.filter(**owner).delete()
    else:
        return HttpResponseBadRequest("Unknown action")
    return redirect("study", key=key)


@require_http_methods(["GET", "POST"])
def account(request, register=False):
    if request.user.is_authenticated:
        return redirect("home")
    data = request.POST if request.method == "POST" else None
    form = UserCreationForm(data) if register else AuthenticationForm(request, data)
    if form.is_valid():
        try:
            with transaction.atomic():
                if register:
                    user = form.save()
                    if "preferences" in request.session:
                        save_preferences(user, request.session["preferences"])
                    import_guest(request.session, user)
                    import_words(request, user)
                    import_writing(request, user)
                    import_speaking(request, user)
                    from .ielts import claim
                    claim(request, user)
                    from . import mock
                    mock.claim(request, user)
                    for record in request.session.get("assessments", []):
                        save_result(user, record)
                else:
                    user = form.get_user()
        except IntegrityError:
            form.add_error(None, "Could not save this account. Please try again.")
        else:
            from .examcenter import claim_runs
            request.session.pop("ielts_work", None)
            request.session.pop("mock_ids", None)
            login(request, user)
            claim_runs(request, user)
            request.session.pop("progress", None)
            request.session.pop("preferences", None)
            request.session.pop("assessments", None)
            for name in ("word_states", "word_attempts", "word_rounds", "writing_entries", "speaking", "game"):
                request.session.pop(name, None)
            return redirect("home")
    return render(request, "account.html", {
        "title": "Create account" if register else "Sign in",
        "register": register, "form": form,
    })
