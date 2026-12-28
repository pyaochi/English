"""Immutable v1 course pack. Subsequent content changes get a new migration."""
from pathlib import Path
from random import Random
from django.db import migrations


PACK = Path(__file__).resolve().parents[1] / "content" / "v1"
COURSES = {
    "A1": "English Foundations", "A2": "Everyday Independence",
    "B1": "Connected English", "B2": "Confident Communication",
    "C1": "Advanced Discourse", "C2": "Precision and Style",
}
TASKS = {
    "grammar": "Change the subject or time in the example. Write two sentences and check the verb forms.",
    "vocabulary": "Cover the explanation. Define the key words in your own words and use one in a new sentence.",
    "reading": "Read once for the main idea. Read again and underline the words that support your answer.",
    "writing": "Write a short message using this pattern in a different situation. Compare the wording and punctuation with the model.",
    "speaking": "Say the example aloud. Pause at each thought group, then give your own version without looking.",
    "listening": "Listen twice without the transcript. Summarize the message, then check the detail you heard.",
}


def rows(name):
    return (line.split("|") for line in (PACK / f"{name}.txt").read_text(encoding="utf8").splitlines() if line)


def load(apps, schema_editor):
    shuffle = Random(24)
    def table(name):
        return apps.get_model("learning", name).objects.using(schema_editor.connection.alias)

    def question(exercise, position, prompt, options, explanation="", passage=""):
        q = table("Question").create(exercise_id=exercise.pk, position=position, prompt=prompt,
                                     kind="choice", explanation=explanation, passage=passage)
        correct = options[0]
        shuffle.shuffle(options)
        for index, text in enumerate(options, 1):
            table("Answer").create(question_id=q.pk, position=index, text=text, correct=text == correct)
        return q

    def link(exam, q, position, code):
        table("ExamQuestion").create(exam_id=exam.pk, question_id=q.pk, position=position, section=code)

    if table("Examination").filter(path_key="placement").exists():
        return
    table("CEFRLevel").filter(pk="B2").update(name="Upper Intermediate")
    table("CEFRLevel").filter(pk="C2").update(name="Proficiency")
    placement = table("Examination").create(path_key="placement", title="CEFR placement test", kind="placement")
    exams, exercises = {}, {}
    for code, title in COURSES.items():
        course, _ = table("Course").get_or_create(
            slug="foundations" if code == "A1" else f"english-{code.lower()}",
            defaults={"title": title, "level_id": code, "position": table("Course").filter(level_id=code).count()+1})
        exams[code] = table("Examination").create(
            path_key=code.lower(), level_id=code, title=f"{code} level examination", kind="mastery")
        exercises[code] = []
        module_title, module_no, unit_no = None, 0, 0
        for fields in rows(code):
            if fields[0].startswith("#"):
                group, topic = fields
                if module_title != group:
                    module_title = group
                    module_no += 1
                    within = 0
                    module, _ = table("Module").get_or_create(
                        course_id=course.pk, position=module_no, defaults={"title": group[1:]})
                within += 1
                unit_no += 1
                unit, _ = table("Unit").get_or_create(
                    module_id=module.pk, position=within, defaults={"title": topic})
                checkpoint = table("Examination").create(
                    checkpoint_id=unit.pk, path_key=f"{code.lower()}-{unit_no}",
                    level_id=code, title=f"{code} · {topic} checkpoint", kind="quiz")
                i = 0
                continue
            name, concept, example, prompt, correct, distractor, other = fields
            skill = list(TASKS)[i]
            i += 1
            key = skill if code == "A1" and unit_no == 1 else f"{code.lower()}-{unit_no}-{skill}"
            lesson, _ = table("Lesson").get_or_create(key=key, defaults={
                "position": i, "unit_id": unit.pk, "title": name, "skill": skill,
                "published": True, "concept": concept, "example": example, "task": TASKS[skill]})
            exercise = table("Exercise").create(
                lesson_id=lesson.pk, title="Quick check", position=1, instructions=lesson.task)
            exercises[code].append(exercise)
            q = question(exercise, 1, prompt, [correct, distractor, other], concept, example)
            link(checkpoint, q, i, code)
    n = 0
    for fields in rows("tests"):
        if fields[0].startswith("#"):
            code = fields[0][1:]
            i = 0
            continue
        prompt, *options = fields
        q = question(exercises[code][i], 2, prompt, options)
        i += 1
        if i <= 3:
            n += 1
            link(placement, q, n, code)
        else:
            link(exams[code], q, i - 3, code)


class Migration(migrations.Migration):
    dependencies = [("learning", "0005_path_exams")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
