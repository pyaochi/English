from django.db import migrations
from django.db.models import Count


def milestones(apps, schema_editor):
    db = schema_editor.connection.alias
    badges = apps.get_model("learning", "Achievement").objects.using(db)
    earned = apps.get_model("learning", "UserAchievement").objects.using(db)
    progress = apps.get_model("learning", "LessonProgress").objects.using(db).filter(
        completed_at__isnull=False)
    for count, title in [(10, "Double digits"), (25, "Steady learner"), (50, "Half century"),
                         (75, "Going strong"), (100, "Century club"), (150, "Trailblazer")]:
        badge, _ = badges.get_or_create(code=f"lessons-{count}", defaults={
            "title": title, "description": f"Complete {count} lessons.", "lessons_required": count,
        })
        users = progress.values("user_id").annotate(total=Count("pk")).filter(total__gte=count)
        for row in users:
            dates = progress.filter(user_id=row["user_id"]).order_by("completed_at")
            earned.get_or_create(user_id=row["user_id"], achievement_id=badge.pk,
                                 defaults={"earned_at": dates[count - 1].completed_at})


class Migration(migrations.Migration):
    dependencies = [("learning", "0020_learning_rewards")]
    operations = [migrations.RunPython(milestones, migrations.RunPython.noop)]
