# Grammar Learning Center

Open `/grammar/`. The searchable reference library has 45 lessons across
six CEFR levels. Its classifications follow a nine-class teaching framework,
with articles included under determiners. The twelve conventional tense
and aspect labels include future constructions with *will*. Levels indicate
recommended study order; no placement or prerequisite is required.

| Level | Lessons | Main focus |
| --- | ---: | --- |
| A1 | 11 | Word classes, noun types, pronouns, articles, present forms |
| A2 | 9 | Determiners, modifiers, verb patterns, past and future, clause types |
| B1 | 9 | Perfect forms, agreement, clauses, sentence structure, punctuation, voice and modals |
| B2 | 8 | Past and future aspect, reported speech, gerunds, infinitives, relatives |
| C1 | 4 | Counterfactuals, modal perfects, inversion, participle clauses |
| C2 | 4 | Subjunctive, clefts, ellipsis, scope and qualification |

Each guide has two guided choices with corrections, three separate quiz
items and a ten-item assessment. Each item offers two choices and an
explanation. Feedback follows submission. Real-life production prompts
are self-guided. Quiz attempts are formative. The first assessment score
of at least 8/10 completes the lesson and grants 10 XP. Retakes preserve
completion. Scores are practice results, not language certifications.

Dashboard skill totals include both the reference library and the CEFR path.
The grammar library counter covers only reference guides. The path retains
its original order and prerequisites. Account bookmarks appear under
Knowledge Library → My bookmarks. Guests can register to keep assessment
history and completion credit; signing into another account discards guest work.

## Authoring

Keep `learning/content/grammar_v1/` with the migration history. The UTF-8
files are frozen inputs to `0009_grammar_library`. Each blank-line-separated
block has a `#slug|topic|title` header, objective, summary, detail (literal
`\n` separates paragraphs), pipe-separated examples and a real-life task.
Fifteen question lines follow in practice, quiz and assessment order. Use
`A [correct/distractor] completion.|Reason.` with one bracketed gap per line.
The importer separates options, shuffles them and stores the answer key
server-side. Extend content with a new migration instead of changing a
previously deployed pack. Test with `python manage.py test learning.test_grammar`.
