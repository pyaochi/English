"""Smoke-test installed packs against an in-memory snapshot, with no live writes."""
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mastery.settings")
import django
from django.conf import settings

source = Path(settings.DATABASES["default"]["NAME"])
settings.DATABASES["default"]["NAME"] = ":memory:"
settings.ALLOWED_HOSTS = ["testserver"]
django.setup()
from django.test import Client
from django.db import connection
from learning.models import StudySet, ExamBankQuestion

connection.ensure_connection()
with sqlite3.connect(source.as_uri()+"?mode=ro",uri=True) as db:
    db.backup(connection.connection)
for level in sys.argv[1:]:
    models = StudySet.objects.filter(test__level_id=level,series="course").select_related("lesson")
    assert models.exists()
    c = Client()
    n = 0
    for row in models:
        for exam,stage in [(row.practice,"learn"),(row.test,"test")]:
            url=f"/workshop/{row.lesson.key}/?section={stage}"
            assert c.get(url).status_code==200
            data={str(item.pk):item.question.answers.get(correct=True).pk for item in exam.items.select_related("question")}
            resp=c.post(url,data)
            assert f"{len(data)} / {len(data)} correct" in resp.content.decode()
            n += len(data)
    print(level,models.count(),n,len(c.session["progress"]),"completions")
print("Active grammar bank:", ExamBankQuestion.objects.filter(active=True,categories__key="grammar").count())
