from django.db import migrations


def milestones(apps, schema_editor):
    alias = schema_editor.connection.alias
    achievements = apps.get_model("learning", "Achievement").objects.using(alias)
    awards = apps.get_model("learning", "UserAchievement").objects.using(alias)
    progress = apps.get_model("learning", "LessonProgress").objects.using(alias)
    for n, title in [(3, "Building momentum"), (6, "Six steps forward")]:
        badge, _ = achievements.get_or_create(code=f"lessons-{n}", defaults={
            "title": title, "description": f"Complete {n} lessons.", "lessons_required": n,
        })
        rows = progress.filter(completed_at__isnull=False).order_by("user_id", "completed_at")
        last = None
        for uid, stamp in rows.values_list("user_id", "completed_at").iterator():
            if uid != last:
                last, count = uid, 0
            count += 1
            if count == n:
                awards.get_or_create(achievement_id=badge.pk, user_id=uid, defaults={"earned_at": stamp})


class Migration(migrations.Migration):
    dependencies = [("learning", "0003_import_foundations")]
    operations = [migrations.RunPython(milestones, migrations.RunPython.noop)]
