# Content expansion ledger

Baseline: 138 sequential path lessons and 45 grammar guides (A1–C2 totals:
59, 27, 27, 26, 22, 22). The original short lessons do not count as new
15-item lessons. There were 678 active grammar bank items, 120 vocabulary
entries and 18 each of reading papers, writing assignments, listening tracks
and speaking sequences. IELTS has one timed form per track.

## Implementation order

1. Preserve path keys and credits. Add a parallel, searchable series using
   the existing course, lesson, question, examination and progress records.
2. Validate lesson packs from A1 to C2. Require examples, direct application,
   practice, explanations and a distinct ten-item mastery test. Keep graded
   keys server-side. Check database counts and repeat imports.
3. Expand vocabulary from attributed sense and pronunciation data. Attach
   supplementary reading, writing and listening to their skill centres.
   Keep independent IELTS resources separate from licensed general English.
4. Use saved performance for private analytics and recommendations. Test
   guest transfer, account isolation, review, scoring, search and progression.
5. Reconcile database counts with targets. Separate structural tests,
   automated evidence checks and editorial validation.

### Course batch 1

A1: five new study sets, 25 practice and 50 assessment questions. All ten
forms rendered and graded with the stored keys in a rolled-back guest
session. The active grammar bank increased from 678 to 753.

A2: four sets, 20 practice and 40 test questions. `tools/check_pack.py A1 A2`
verified all nine completions against a copy. Grammar bank: 813.

B1: four sets, 60 more responses tested through both forms. Grammar bank: 873.

B2: three sets on counterfactual time, reporting passives and focus.
All 45 questions submitted and scored. Grammar bank: 918.

C1: three sets on inversion, attachment and reporting. All 45 questions
submitted and scored. Grammar bank: 963.

C2: three sets on scope, comparative ellipsis and stance. All 45 items
scored. Across levels: 22 new lessons and 330 questions. Bank: 1,008
active grammar items, 1,004 distinct stems before editorial cleanup.

## Subsequent batches

| Bank | Added since baseline | Available in Application | Minimum remaining |
| --- | ---: | ---: | ---: |
| In-depth course | 600 | 600 | 0 by count |
| Grammar | 1,839 | 2,517 | 0 by count |
| Vocabulary | 1,880 | 2,000 | 0 by count |
| Reading | 482 | 500 | 0 by count |
| Listening | 282 | 300 | 0 by count |
| Writing | 282 | 300 | 0 by count |
| Speaking | 282 | 300 | 0 for this release |
| IELTS reading workshops | 12 | 12 | 0 for this release |
| Grammar flashcards | 221 | 221 | 0 for this release |
| Grammar guides with recall cards | 45 upgraded | 45 | 0 |
| Pathway lessons with transfer practice | 138 upgraded | 138 | 0 |

The 783 published lessons include the existing 183. The 776 comprehension
workshops use additional lesson rows for storage and are excluded from that
total. Each level has 100 course workshops, for 3,000 practice and 6,000 assessment items.
Migration 0032 and the guides import add independent exercises, solutions and
summaries to all 45 original grammar guides. They retain their original two
guided questions, three quiz items and ten assessment items. The 45 upgrades
are tracked separately from the new course workshops. The preceding batch
added five A1 conversation lessons, four A2 and four B1 grammar lessons,
and one C1 lesson on relative clauses. Three overlapping drafts were excluded.

### Sequential batches

- A1 14–23 (`A1-02-everyday.txt`): authored, validated and inserted ten
  lessons on local services and home tasks. Added 50 practice and 100 test
  questions. All 345 A1 items graded in a database copy; 23 completions.
  Repeat dry run found zero additions. Integrity and foreign keys passed.
  Reading checkpoints can retain a verified excerpt of the source.
- A1 24–33 (`A1-03-classroom.txt`): ten lessons on classroom instructions,
  word stress, plural sounds and communication. Added 50 practice and 100
  test questions. Reviewed similar prompts, graded all 495 A1 items and
  recorded 33 completions in a copy. Zero repeat additions; SQLite checks passed.
- A1 34–43 (`A1-04-sentences.txt`): ten lessons on sentence forms and
  free-time conversation. Added 50 practice and 100 assessment items,
  shared with the grammar bank. All 645 A1 items graded, 43 completions
  in a copy. Zero repeat additions; SQLite and grammar checks passed.
- A1 44–53 (`A1-05-travel.txt`): ten hotel and transport lessons. Added
  50 practice and 100 test items, including 30 shared grammar items.
  All 795 A1 items graded; 53 completions in a copy. Integrity, foreign
  keys, stored content and repeat import checks passed.
- A1 54–63 (`A1-06-food.txt`): ten lessons on food and daily life; 50
  practice and 100 test items, including 45 shared grammar items. All 945
  A1 answers graded and 63 completions in a copy. SQLite checks passed,
  repeat additions zero. Use `python tools/review_course.py FILENAME.txt`
  before importing a new file for exact and similar prompt screening.
- A1 64–73 (`A1-07-writing.txt`): ten writing and everyday number lessons,
  50 practice and 100 test questions. Similar stems reviewed before import.
  All 1,095 A1 answers graded and 73 completions in a copy. SQLite checks
  passed; no additional records on repeat.
- A1 74–83 (`A1-08-people.txt`): ten lessons on describing people, work
  and relationships. Added 50 practice and 100 assessment items including
  15 shared with grammar. Checked all 1,245 A1 answers and 83 completions
  in a copy. SQLite checks passed and a repeat dry run added nothing.
- A1 84–93 (`A1-09-outdoors.txt`): ten outdoor and hobby lessons, 50
  practice and 100 test items, 30 shared with grammar. Fixed an extra
  blank and replaced a similar prompt. All 1,395 A1 answers graded;
  93 completions in a copy. Integrity, foreign keys and repeat checks passed.
- A1 94–100 (`A1-10-community.txt`): level-closing batch of seven lessons
  with 35 practice and 70 assessment items. A1 now has 100 workshops,
  500 practice and 1,000 test questions. All 100 completed in a copy.
  Repeat import created zero records. SQLite integrity and foreign keys passed.
- A2 9–18 (`A2-02-shopping.txt`): ten shopping and quantity lessons.
  Added 50 practice and 100 test items including 75 shared grammar questions.
  All 270 A2 answers graded; 18 completions in a copy. SQLite and foreign
  keys passed. No additional records on repeat dry run.
- A2 19–28 (`A2-03-neighbours.txt`): ten lessons on neighbours and messages,
  50 practice and 100 assessment questions including 60 shared grammar items.
  All 420 A2 answers graded and 28 completions in a copy. Integrity,
  foreign keys and repeat dry run passed.
- A2 29–38 (`A2-04-stories.txt`): ten lessons on past events, storytelling
  and pronunciation. Added 50 practice and 100 assessment questions,
  including 45 shared grammar items. All six levels completed in a copy.
  Repeat dry run, integrity and foreign-key checks passed.
- A2 39–48 (`A2-05-plans.txt`): ten lessons on plans, choices and changes.
  Added 50 practice and 100 assessment items including 90 shared with grammar.
  In-memory grading verified 720 A2 answers and 48 completions. Integrity,
  foreign keys and repeat dry run passed.
- Added 52 A2, 92 B1, 97 B2, 95 C1 and 96 C2 workshops in batches of up to ten.
  Some analyse identified writing models with separate teaching and assessments.
  Repeat course import verified all six levels without additions.
- Added 271 listening exercises in 27 batches of ten and one final exercise:
  50 each at A1–B2, 40 at C1 and 31 at C2. Total: 18 original tracks plus
  282 workshops, with 1,216 questions. New tracks alternate two synthetic voices.
  Repeated question structures, distractor quality, CEFR fit and pronunciation
  still need individual editorial review.
Baseline resource counts are inventories; legacy items may need editing to
meet the new criteria. The twelve IELTS reading workshops are separate from
the general reading total. No additional full mock form has been installed.

Grammar expansion: 1,785 items shared with the courses plus 54 standalone items. The previous
1,767 accepted their stored answers and rejected blanks. Comparing normalized
prompt, sorted choices, passage and matching parts found 1,767 distinct combinations.
Repeated punctuation stems have different sentences; the repeated inversion
stem has different subjects and auxiliaries. This check cannot prove semantic
uniqueness. The bank is still heavily weighted toward multiple choice (2,460).
The other formats are matching, short answer, true/false, gap, correction,
arrangement, transformation, inflection and grammatical identification.

Initial vocabulary expansion: two A1 groups, an A2 rail travel group and C1 and C2 collections
linked to the proposal and rhetorical criticism workshops. The 2,166 dictionary candidates from
`tools/lexicon.py` are unreviewed drafts outside the import directory.
Review counters start at migration 0029. Delayed recall only counts a
previously learned word due on a later date. Cards include self-ratings.

### Vocabulary batches 2–38

Added 1,830 headwords in 36 batches of 50 and a final batch of 30 via
`tools/import_lexicon.py`. Each transaction checked the source fields and
collection links against the saved records. The regular `import_expansion`
command also loads these files. Migration 0033 fills the 120 original entries'
related forms, combinations and learner notes without changing their IDs.

Available in Application: A1 309, A2 280, B1 490, B2 546, C1 202, C2 173.
Every entry feeds the GitHub Pages word bank and vocabulary flashcards.
The 221 grammar cards count separately. Browser study sets use alphabetical
groups of up to 50 within the selected level, independent of import batches.

Sources and permissions: `static/word-credits.txt`. `sources.tsv` records
WordNet POS/offset and Tatoeba IDs where used; blanks denote authored examples
or entries. Simplified glosses and original examples include beginner material.
Level labels are estimates. Automated example matching, pronunciation conversion
and extraction of word combinations require further editorial review. A broader
category, related word or comparison is indicated when a synonym or direct
opposite is unavailable. Counts measure inventory, not editorial approval.

### Reading and writing release

`tools/import_literacy.py reading` imported 47 packs of ten and one of three.
There are 120 new A1–A2 everyday texts and 353 B1–C2 historical extracts.
The 473 additions supply 1,892 questions; the earlier workshops supply 36
and the original papers 114. Total: 500 passages, 2,042 questions.
The archive draws on SQuAD 1.1 and Wikipedia contributors under CC BY-SA 4.0.
See `static/reading-credits.txt` and `learning/content/plus/reading/sources.tsv`.
Automated selection, adaptation and level estimates require editorial review.
The question keys and quoted evidence were checked against the source packs.

`tools/import_literacy.py writing` added 27 packs of ten and one of four.
The 120 beginner replies build on the everyday texts; 154 higher-level tasks
include briefings, synthesis, reviews, narrative and editing. Migration 0034
adds teaching notes to the 18 original tasks. All 300 have model responses,
grammar guidance, revisions, analysis and four review criteria. Short tasks
practise one writing skill and are not full IELTS simulations.

| Available in Application | A1 | A2 | B1 | B2 | C1 | C2 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reading | 65 | 64 | 95 | 135 | 94 | 47 | 500 |
| Writing | 64 | 64 | 44 | 44 | 45 | 39 | 300 |
| Course | 100 | 100 | 100 | 100 | 100 | 100 | 600 |
| Listening | 56 | 55 | 54 | 54 | 45 | 36 | 300 |
| Speaking | 50 | 50 | 50 | 50 | 50 | 50 | 300 |

Original reading, listening and IELTS expansion packs: 36, 42 and 18 questions respectively.
Each explanation quotes a checked substring of the source. The eleven local
PCM waveforms contain nonzero samples and run 17–54 seconds. The Windows
editor utility `tools/workshop_audio.ps1` uses installed SAPI voices.
The initial writing and speaking packs each add one task per level, with further writing at
C1 and C2 and further speaking at B1 and B2. New assignments have
four self-assessment criteria and model analysis. Writing reviews cover nine
areas with rule-based prompts; they cannot establish meaning or proficiency.

`/insights/` uses the signed-in user's saved work. Time is estimated from
focused, recently active study pages, with one database row per account and
UTC minute. Short visits may be missed. Rolling periods cover 1, 7 and 30
days. Skill averages use labelled objective responses; they do not rate
pronunciation or essay quality. Recommendations use missed topics, word
history, recent writing and speaking feedback and available mock estimates.
Trends compare adjacent windows and require scores on both sides. Scored
vocabulary rounds exclude self-ratings. Writing flag rates use the latest
locally reviewed version per task. Speaking counts include responses in
unfinished sessions; finished sessions are reported separately.

## Grammar, pathway and IELTS enrichment

Release scope: two new application cards for each of the 45 guides, one
additional task with a worked response for each of the 138 existing pathway
lessons, and six IELTS reading workshops per track. These are coverage goals
chosen for this release. Existing lesson keys, assessment scores and XP rules
are unchanged. The 90 new cards supplement the 131 browser review cards.
The shared files `guide-cards.txt` and `pathway-practice.txt` under
`learning/content/plus/` feed both Django and the public export.

Eight original IELTS workshops add 40 questions. The six B2 General Training
workshops have 30 questions and the six C1 Academic workshops have 28.
These are reading practice sets; they do not produce official IELTS results.
Repeated import verified all 12 without additions. Export: 1,951 activities
and 13,255 question records before the browser adds its 12 grammar reviews.

## Speaking expansion

The working target for this release was 300 three-turn activities, 50 per
CEFR level. Starting from 26, added 46 each at A1, A2, C1 and C2 and
45 each at B1 and B2 in level order. The 30 packs in `learning/content/plus/speaking/`
contain 60 pronunciation drills and 214 conversations. The original 18
activities and eight earlier additions remain available under their existing keys.

Total: 71 drills, 229 conversations and 900 prompted turns. Practice includes
spoken models, written cues and self-review. Models are examples; alternative
wording is possible in conversations. The browser recorder uses microphone
permission on demand and keeps audio local to the page. Device voices may
miss intended stress or intonation. Self-review does not certify pronunciation.
The import reads back all fields and repeat imports verified 47 expansion
records per level without additions. The new export contains 2,225 activities
before the 12 runtime grammar reviews.

## Reproduction

Run migrations, then `python manage.py import_expansion --dry-run` followed
by `python manage.py import_expansion`. Repeating the import created zero
additional records. Use `--series` and `--level` to limit scope. Each level
of each series is atomic. `python manage.py audit_expansion` checks stored
keys, explanations, bank metadata and recordings. `tools/check_pack.py A1 A2 B1 B2 C1 C2` checks
course submissions in an in-memory database copy. Run Django tests for
review intervals, private histories, answer keys and replay safeguards.

Course and listening release: isolated grading accepted 9,000 course answers and
recorded 600 completions. The export has 1,943 activities and 13,215 question
records. All 300 listening files and transcripts were distinct. Browser checks
at 360 and 1,366 pixels covered both catalogues, level filters, question keys
and explanations. Playback was sampled. SQLite integrity check returned `ok`.

Historical verification: all 120 Django tests passed at A1 close. In-memory course runs
graded all 2,520 answers across six levels. A separate rolled-back run graded all 45 guides.
The installed audit verified 192 workshops. A previous signed-in check opened the initial 41
workshops, submitted each test, opened the 30 new word pages, scored
five random ten-format grammar papers and rendered the insights page.
SQLite integrity and foreign-key checks passed. Playback was checked at
the file level; spoken quality and device controls still need listening QA.
