"""Practice conversions and diagnostic estimates, never certification."""
from collections import Counter
from math import floor
import re

from .content.ielts_v1.mock import AUDIO, INTERVIEW, TABLE, WRITING
from .content.ielts_v1.mock_reading import READER
from .ielts import normalize
from .writing_feedback import WORD, LINKS, edit

# Minimum raw marks for bands 1, 1.5, ... 9. Real boundaries vary by paper.
CUTS = {
    "listening": (1, 2, 3, 4, 6, 8, 10, 13, 16, 18, 23, 26, 30, 32, 35, 37, 39),
    "academic":  (1, 2, 3, 4, 6, 8, 10, 13, 15, 19, 23, 27, 30, 33, 35, 37, 39),
    "general":   (1, 2, 4, 6, 9, 12, 15, 19, 23, 27, 30, 32, 35, 36, 37, 38, 40),
}


def half(value):
    return min(9.0, max(0.0, floor(value * 2 + .5) / 2))


def convert(scale, raw):
    return max([0.0] + [1 + i / 2 for i, mark in enumerate(CUTS[scale]) if raw >= mark])


def paper(track, skill):
    return AUDIO if skill == "listening" else READER[track]


def objective(track, skill, answers):
    scale = "listening" if skill == "listening" else track
    items = [item for section in paper(track, skill) for item in section["questions"]]
    correct, totals, keys = Counter(), Counter(), []
    for number, item in enumerate(items, 1):
        match = normalize(answers.get(str(number), "")) in map(normalize, item["accepted"])
        totals[item["kind"]] += 1
        correct[item["kind"]] += int(match)
        keys.append(dict(item, correct=match, number=number, given=answers.get(str(number), "")))
    raw = sum(correct.values())
    rows = [(kind, f"{correct[kind]}/{total}", correct[kind] / total) for kind, total in totals.items()]
    return dict(band=convert(scale, raw), raw=raw, rows=rows, keys=keys, source="Answer key")


ADVICE = {
    "Task Achievement": "Identify the main contrast and support it with accurate figures, or address all three letter points in the appropriate tone.",
    "Task Response": "State your own view and develop each side with a different example. Check the conclusion against your position.",
    "Coherence and Cohesion": "Give each paragraph one purpose. Read only the topic sentences to check the sequence.",
    "Lexical Resource": "Replace repeated vague words with precise topic phrases. Practise explaining the same idea in two ways.",
    "Grammatical Range and Accuracy": "Review tense and agreement. Combine two related statements using although or because, then check the clause boundaries.",
    "Fluency and Coherence": "Record a second long turn. Use four keywords to stay on topic and replace repeated restarts with short pauses.",
    "Pronunciation": "Replay a short recording slowly. Mark stressed words, practise final consonants and ask a listener to transcribe the result.",
    "Multiple choice": "Underline what distinguishes the options. Check the final decision after a correction.",
    "Map labeling": "Face north from the gate and trace each turn before selecting a letter.",
    "Matching headings": "Summarise each paragraph in five words before comparing the headings.",
    "Matching information": "Scan for a distinctive detail and verify its paraphrase in context.",
    "Match each responsibility to a speaker": "Track who finally accepts each task, including changes of plan.",
}


def diagnose(result):
    rows = sorted(result["rows"], key=lambda r: r[2])
    strong = [r[0] for r in reversed(rows) if r[2] >= .7]
    weak = [r[0] for r in rows if r[2] < .7]
    focus = rows[0][0]
    tip = ADVICE.get(focus, "For " + focus.lower() + ", predict the missing word type and check spelling, plurals and the word limit.")
    if "Given" in focus:
        tip = "For each statement, find evidence for it and against it. Choose Not Given only when neither case is supported."
    if "keys" in result:
        missed = [str(q["number"]) for q in result["keys"] if not q["correct"] and q["kind"] == focus]
        if missed:
            tip = f"Revisit {focus} (questions {', '.join(missed)}). {tip}"
        else:
            tip = "All 40 answers were correct. Try a different source under the same time limit to check transfer."
    elif "tasks" in result:
        tip = f"{rows[0][1].split(' · ')[0]} — {focus}: {tip}"
    result.update(strengths=strong[:2], weaknesses=weak[:2], recommendation=tip)
    return result


def language(text, target, spoken=False):
    words = WORD.findall(text.lower())
    n = len(words)
    clauses = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if WORD.search(s)]
    errors = sum(edit(s, spoken=spoken)[2] for s in clauses)
    structures = set(re.findall(r"\b(although|while|if|when|because|which|who|unless|whereas|since|that)\b", text.lower()))
    variety = len(set(words)) / max(n, 1)
    cap = min(8, 2 + 6 * min(n / target, 1), 1 + len(set(words)) / 7) if n else 0
    lexical = min(cap, 2 + 7 * variety + min(1, len({w for w in words if len(w) >= 8}) / 8))
    grammar = min(cap, 5 + min(3, len(structures) * .65) - 4 * errors / max(1, len(clauses)))
    return n, cap, half(lexical), half(grammar), errors


def written(track, index, text):
    essay = index == 2
    n, cap, lex, grammar, errors = language(text, 250 if essay else 150)
    paras = len([p for p in text.splitlines() if p.strip()])
    links = len(set(LINKS.findall(text.lower())))
    coherence = half(min(cap, 2 + min(paras, 4) + min(links / 2, 2)))
    if essay:
        cues = [r"employ|compan|business|firm", r"worker|individual|employee|people",
                r"pay|fund|cost|fee|financ", r"believe|opinion|agree|should|view"]
    elif track == "general":
        cues = [r"dear", r"enjoy|appreciat|useful|excellent|helpful", r"difficult|problem|unfortunately|however|lack", r"suggest|recommend|could|would"]
    else:
        cues = [r"bus", r"rail|train", r"ferr", r"\b(48|42|36|18|30|54|6|9)\b"]
    hits = sum(bool(re.search(c, text, re.I)) for c in cues)
    task = half(min(cap, 1 + hits * 1.75))
    scores = {"Task Response" if essay else "Task Achievement": task,
              "Coherence and Cohesion": coherence, "Lexical Resource": lex,
              "Grammatical Range and Accuracy": grammar}
    return dict(scores=scores, evidence=f"{n} words · {paras} text blocks · {hits}/4 topic cues · {errors} possible language issues")


def writing(track, answers, assessments=None):
    tasks = assessments or [written(track, i, answers.get(str(i), "")) for i in (1, 2)]
    rows = []
    for i, task in enumerate(tasks, 1):
        task["mean"] = sum(task["scores"].values()) / 4
        rows.extend((name, f"Task {i} · {v:g}", v / 9) for name, v in task["scores"].items())
    return dict(band=half((tasks[0]["mean"] + 2 * tasks[1]["mean"]) / 3),
                rows=rows, tasks=tasks, source="AI estimate" if assessments else "Local writing estimate")


def speaking(answers, assessment=None):
    count = sum(len(prompts) for _, _, prompts in INTERVIEW)
    text = "\n".join(answers.get(str(i), "") for i in range(1, count + 1))
    n, cap, lex, grammar, errors = language(text, 350, True)
    scores = {"Fluency and Coherence": int(answers.get("flow") or 0),
              "Lexical Resource": lex, "Grammatical Range and Accuracy": grammar,
              "Pronunciation": int(answers.get("sound") or 0)}
    if assessment:
        scores = assessment["scores"]
    missing = [] if assessment or not n else [k for k in ("flow", "sound") if not answers.get(k)]
    if not n and not assessment:
        scores = dict.fromkeys(scores, 0)
    rows = [(k, v, v / 9) for k, v in scores.items()]
    return dict(band=None if missing else half(sum(scores.values()) / 4), rows=rows,
                pending=missing, source="AI audio estimate" if assessment else "Transcript + self-assessment",
                evidence=assessment["evidence"] if assessment else f"{n} transcript words · {errors} possible language issues")


def evaluate(track, skill, answers):
    if skill == "writing":
        result = writing(track, answers)
    elif skill == "speaking":
        result = speaking(answers)
    else:
        result = objective(track, skill, answers)
    return diagnose(result)
