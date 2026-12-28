from django.contrib import admin

from . import models


class ContentAdmin(admin.ModelAdmin):
    list_per_page = 40
    search_fields = ["title"]


@admin.register(models.Lesson)
class LessonAdmin(ContentAdmin):
    list_display = ("title", "key", "skill", "unit", "position", "published")
    list_filter = ("published", "skill")
    search_fields = ("title", "key")
    autocomplete_fields = ("unit",)

    def get_readonly_fields(self, request, obj=None):
        return ("key",) if obj else ()


@admin.register(models.Question)
class QuestionAdmin(ContentAdmin):
    search_fields = ("prompt",)
    autocomplete_fields = ("exercise",)
    list_filter = ("kind",)


@admin.register(models.Answer)
class AnswerAdmin(ContentAdmin):
    search_fields = ("text",)
    autocomplete_fields = ("question",)


@admin.register(models.VocabularyEntry)
class VocabularyAdmin(ContentAdmin):
    search_fields = ("term",)
    autocomplete_fields = ("lessons",)
    filter_horizontal = ("collections",)
    list_filter = ("level", "collections")


admin.site.register(models.WordCollection)
admin.site.register(models.ReadingPaper)
admin.site.register(models.ListeningTrack)
admin.site.register(models.WritingTask, ContentAdmin)
admin.site.register(models.SpeakingLesson, ContentAdmin)


@admin.register(models.ExamQuestion)
class ExamItemAdmin(ContentAdmin):
    autocomplete_fields = ("exam", "question")
    search_fields = ("exam__title", "question__prompt")
    list_display = ("exam", "position", "question", "points")


@admin.register(models.Exercise)
class ExerciseAdmin(ContentAdmin):
    autocomplete_fields = ("lesson",)


admin.site.register([models.Course, models.Module, models.Unit, models.Examination,
                     models.Achievement], ContentAdmin)


@admin.register(models.GrammarGuide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ("lesson", "topic")
    list_select_related = ("lesson",)
    search_fields = ("lesson__title", "topic", "objective")
    autocomplete_fields = ("lesson", "quiz", "assessment")

@admin.register(models.ExamCategory)
class ExamCategoryAdmin(ContentAdmin):
    prepopulated_fields = {"key": ("title",)}
    search_fields = ("key", "title")


@admin.register(models.ExamPaper)
class ExamPaperAdmin(ContentAdmin):
    list_display = ("title", "category", "size", "level", "duration_minutes", "pass_percent")
    list_filter = ("category", "level", "size")
    search_fields = ("title", "slug")


@admin.register(models.ExamBankQuestion)
class ExamBankQuestionAdmin(ContentAdmin):
    list_display = ("prompt", "level", "format", "input", "points", "active")
    list_filter = ("level", "format", "input", "active")
    search_fields = ("prompt", "explanation", "source")
    filter_horizontal = ("categories",)


@admin.register(models.ExamRun)
class ExamRunAdmin(admin.ModelAdmin):
    list_display = ("paper", "user", "started_at", "submitted_at", "score", "max_score", "passed")
    list_filter = ("paper__category", "passed", "reason")
    search_fields = ("paper__title", "user__username")
    readonly_fields = ("token",)


@admin.register(models.ExamRunQuestion)
class ExamRunQuestionAdmin(admin.ModelAdmin):
    list_display = ("run", "position", "bank_question")
    list_select_related = ("run", "bank_question")
    search_fields = ("run__paper__title", "bank_question__prompt")


@admin.register(models.ExamRunResponse)
class ExamRunResponseAdmin(admin.ModelAdmin):
    list_display = ("run", "item", "is_correct", "points")
    list_select_related = ("run", "item")
    search_fields = ("run__paper__title",)
