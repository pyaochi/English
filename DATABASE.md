# English Mastery database

The application uses Django 5.2 migrations and SQLite. `learning/models/`
contains 44 concrete models. Django supplies users, permissions, sessions
and the admin log. `User` below refers to `settings.AUTH_USER_MODEL`.
Foreign keys reference numeric IDs except for `CEFRLevel.code`.

## Relationships

```text
User ── 1:1 Profile ── optional level ── CEFRLevel
CEFRLevel → Course → Module → Unit → Lesson → Exercise → Question → Answer
Lesson ── 0..1 GrammarGuide ── quiz and assessment → Examination
CEFRLevel → VocabularyEntry ↔ Lesson
WordCollection ↔ VocabularyEntry
User → WordState ← VocabularyEntry
User → WordAttempt
Optional User → IELTSPractice
Optional User → IELTSMock
CEFRLevel → WritingTask ← WritingEntry ← User
CEFRLevel → SpeakingLesson ← SpeakingSession ← User
User → LessonProgress ← Lesson
       LessonProgress ── 0..1 XPEvent
User → DailyActivity
User → UserAchievement ← Achievement
User → LearningGoal
User → Bookmark ← Lesson
User → PersonalNote ← Lesson
User → Conversation → TutorMessage
       Conversation → optional lesson
Examination → ExamQuestion ← Question
Examination ── 0..1 ReadingPaper
Examination ── 0..1 ListeningTrack
User → ExamAttempt ← Examination
       ExamAttempt → ExamResponse ← ExamQuestion
                     ExamResponse → optional Answer
       ExamAttempt ── 0..1 ExamResult ── 0..1 IELTSAssessment
CEFRLevel → ExamBankQuestion ↔ ExamCategory
ExamCategory → ExamPaper → ExamRun ← optional User
ExamRun → ExamRunQuestion → ExamBankQuestion
ExamRunQuestion ── 0..1 ExamRunResponse ← ExamRun
```

Arrows along the content hierarchy and from users represent one-to-many
relationships. `↔` is many-to-many. `ExamQuestion` also implements a
many-to-many link, with position, section and maximum points for each item.

### Curriculum and authoring

`curriculum.py` defines the six allowed CEFR codes. Each ordered item has
a positive position unique within its parent. To reorder items without a
collision, move one to an unused position first, within a transaction.
Lesson keys are unique, stable URL and guest-session identifiers; signed-in
history uses foreign keys. Only published lessons are visible to learners.
The dashboard recommends the next unlocked lesson, checkpoint or level
exam from `learning/pathway.py`. Profile edits do not grant level credit.
The level selector shows the learner's self-reported level or the recommended
course level. Skill totals cover all published lessons. The hero progress
bar covers the recommended unit. Lifetime XP includes retired content.

Use `/admin/` with staff status and appropriate model permissions. Create
courses under levels, then modules, units and lessons. Fill the concept,
example and task before publishing. Add exercises and questions under a
lesson, and options or accepted answers under each question. Answer position
supports ordering, `match_text` holds a paired value, and `correct` marks
accepted options. Questions can carry a passage, audio URL and explanation.
Vocabulary senses have separate definitions and can appear in multiple lessons.
Private learner records are excluded from the content admin.

Deleting a parent removes dependent curriculum rows unless a protected
reference blocks it. Progress, notes and bookmarks protect their lessons.
Exam items protect bank questions; attempts protect exams; responses protect
items and selected answers. Retire used lessons by unpublishing them. Treat
published exams and referenced questions as immutable after use: clone them
for revisions. Historical content snapshots are not implemented.

### Authentication and learner state

`learner.py` creates a profile on normal Django user creation. The profile's
CEFR level is optional until selected or assessed. User deletion cascades to
owned records and their dependent rows. Use `create_user()` or Django forms
so passwords are hashed and the profile signal runs.

* Guests keep ISO timestamps in database-backed sessions. Registration
  imports known lesson keys in timestamp order in the account transaction.
  Signing into an existing account loads that account's history instead.
* `learning.progress.complete(user, lesson)` is the write boundary for
  completions. No row means unstarted. An optional row with a null completion
  can store a checkpoint. Completion sets the timestamp, writes one 10-point
  XP event, records one daily activity per UTC date and grants any newly
  eligible lesson-count achievements in one transaction. Reviews are idempotent.
  Direct edits to progress bypass these side effects.
* `0020_learning_rewards` adds `Profile.game`, a server-managed JSON field
  for the dated bonus ledger, first passes, heart settings and question
  review schedule. `learning/game.py` locks the profile during account
  updates. Reward keys identify one exam, milestone, period or recall stage.
  Assessment-center first passes use `examcenter:<paper_id>` in the same ledger.
  Guest state uses the database session and transfers on registration.
  `0021_milestones` adds six badges and credits prior qualifying completions.
* XP sums lesson events and bonus ledger points. Streaks use distinct activity dates
  ending today or yesterday, stopping at the first gap. Goals specify a
  positive XP or lesson target and inclusive date range; a single date
  represents a daily goal. `/profile/` edits the current UTC day's XP target.
  The latest daily XP setting carries forward until changed; the default
  target is one lesson's XP. The weekly strip marks qualifying learning dates
  from Monday through Sunday. Guest preferences use database-backed sessions.
* A learner has at most one bookmark and one editable note per lesson.
  `/study/<key>/personal/` accepts authenticated CSRF-protected POSTs only.
  Ownership always comes from the session. `/library/?saved=1` filters by
  that user. Notes are limited to 10,000 characters and rendered escaped.
* Conversations can reference a lesson. Each message has a role, text and
  creation time; message IDs define order. Deleting a conversation removes
  its messages. Deleting its lesson clears only the optional reference.
  `/tutor/` scopes the five latest saved conversations to the signed-in user.
  `/tutor/ask/` accepts a consented authenticated POST. Provider calls happen
  outside the write transaction. A validated reply creates one conversation
  and its two messages atomically. Only the new question goes to the provider.
  Plan retention for exchanges beyond the five displayed.

### Exams and IELTS

`assessment.py` separates reusable examination definitions from attempts,
responses and grading. Multiple attempts are allowed. An attempt starts
with a timestamp; submission must follow or equal it. A response references
one item from that exam, and stores either a selected answer from the same
question or free text. Scores may be pending and cannot exceed the item
value. A submitted attempt can receive one result with a positive maximum,
bounded score, grading time and feedback.

Academic and General Training results support four IELTS bands in half-point
increments from 0 to 9. `IELTSAssessment.overall` rounds the mean to the
nearest half band, rounding ties upward. CEFR exams are graded separately
from IELTS. Official IELTS band estimates and live AI grading remain later
work; the assessment center's writing feedback is provisional.

`0025_ielts_practice` and `0026_ielts_guest_owner` store each IELTS draft or
submission as a new `IELTSPractice` version, indexed by owner, track, activity
and ID. `learning/content/ielts_v1/` supplies the prompts and review keys;
preserve question order and use new activity keys for revisions. Guest access
requires both a null owner and membership in the session's `ielts_work` list.
Registration assigns these rows to the new user. Session expiry leaves
unclaimed rows inaccessible; plan a retention policy for those rows before
deployment. No microphone audio is stored. This history is separate from
`IELTSAssessment` and CEFR progression.

`0027_ielts_mock` adds timed examination records. `IELTSMock` stores the
track, mode, opaque token, current stage, timestamps, answer sheets,
criterion details and estimated band. A full attempt progresses through
Listening, Reading, Writing and Speaking. A new clock starts only on the
current stage's Begin POST. Stage checks and transactional updates prevent
late saves or duplicate submissions from overwriting completed work.
The overall estimate can remain null until speaking ratings are supplied.
Opt-in AI assessment replaces one skill result under a row lock. Comparisons
are restricted to the owner's previous completed runs of the same type.

Guest ownership requires a null owner and the primary key in the database
session's `mock_ids` list. Registration claims those records. Existing-account
login clears guest references. Include unclaimed mocks in retention planning;
protect transcripts and responses in backups. Keep form 01 prompts and answer
ordering stable for historical review. New forms should have explicit version
identifiers. Mock results do not create `IELTSAssessment` rows, XP or CEFR credit.

### Examination center

`examcenter.py` adds a practice system separate from the official
`Examination`/`ExamAttempt`/`ExamResult` tables. It never writes pathway
progress or CEFR clearance.

* `ExamCategory` holds the 13 catalog categories. `ExamPaper` belongs to one
  category and stores a validated size (5–100), optional CEFR level, timer and
  pass mark. Level and mastery papers require a level; all other categories
  forbid one. `module` is catalog-only and links to official checkpoints.
* `ExamBankQuestion` stores CEFR level, format, input type, prompt, optional
  passage/audio, JSON `choices`, `parts`, `answer`, `rubric`, explanation,
  points, source, a unique content `fingerprint`, an `active` flag and
  many-to-many category tags. Save recalculates the fingerprint. Validation
  requires one keyed answer for choice formats, an answer per part for
  matching, 1–20 accepted answers for typed formats, or a word-target rubric
  for writing. Retired rows remain so historical snapshots and references stay
  valid; new selection only uses active rows.
* `ExamRun` is one timed attempt. It stores an opaque UUID token, optional
  owner (null for guests), paper, start and deadline, optional submission time
  and reason, JSON `draft`, score, maximum, pass flag and placement code.
  Constraints keep the deadline at or after the start, submission at or after
  the start, and score within the maximum. `ExamRunQuestion` fixes each
  attempt's shuffled order and snapshot (choices, parts, key, passage, audio,
  points, rubric, explanation), unique by run/position and run/question.
  `ExamRunResponse` is one response per item with the stored answer, correctness,
  points and per-part or rubric details; validation prevents a response from
  referencing another attempt's item or exceeding that item's points.
* Selection uses deterministic blueprint helpers in `exam_import.py`: category
  and size determine skill/level/format buckets, respecting per-level capacities.
  Seeds use `exam_seed.py`; the catalog and bank are validated before write.
* Guest ownership requires the run token in `request.session["exam_runs"]`
  even when `user` is null. Registering or signing in calls `claim_runs()` to
  attach those guest attempts to the account. Drafts autosave through a
  CSRF-protected JSON endpoint; expiry grades only the saved draft. Re-submitting
  is idempotent and late answers are ignored.
* Objective grades are stored in `ExamRunResponse`. Extended writing uses a
  local 0–5 rubric and stores criteria, word count and sentence/paragraph
  counts in `details`, explicitly labelled provisional and not a certified
  band. Placement runs also store a recommended A1–C2 starting level without
  changing the profile's official level.

## Integrity and performance

Normal `save()` calls run `full_clean()` including field, relationship,
uniqueness and constraint validation. Database constraints enforce foreign
keys, unique pairs, positions, dates, score ranges and half bands. Cross-table
rules such as answer membership are checked in Python. `bulk_create`,
`QuerySet.update`, raw SQL and fixture loading bypass some or all Django
validation and signals. Validate imports separately and do not use bulk
writes for completion logic.

Foreign keys are indexed. Composite indexes support sibling order, user
history, daily dates, exam attempts, conversation messages, level/term
lookups and published skill filtering. Lesson lists paginate at 24 with
joined curriculum parents; question sets should prefetch answers only for
the current page. Admin content lists paginate at 40 with autocomplete
for large question and lesson selectors.

SQLite uses `IMMEDIATE` transactions and a ten-second busy timeout. It
serializes writers. For a multi-worker deployment, move to PostgreSQL,
remove SQLite-specific database options and verify lock behavior under
load. Completion uses a per-user `select_for_update()` on supporting engines.

## Migration and verification

Back up the database while writes are stopped. Run `python manage.py migrate`
with the project virtual environment. `0002_architecture` creates tables,
constraints and indexes. `0003_import_foundations` seeds six CEFR levels,
the original six lessons and first-lesson achievement, backfills profiles,
imports existing completions with their dates and awards, then removes
`Completion`. Unknown legacy keys abort the import for explicit mapping.
The frozen catalog in the migration is independent of runtime content.
`0004_milestones` adds three- and six-lesson badges and backfills awards
using the applicable historical completion dates. Reversing this data
migration retains awards to preserve learner history.
`0005_path_exams` adds the optional unique path key, checkpoint-to-unit
relationship and highest level cleared by a result. `0006_cefr_courses`
loads the course pack and `0007_a1_practice` adds independent A1 checkpoints.
Both content migrations preserve rows on reversal. See [CURRICULUM.md](CURRICULUM.md).
`0022_examcenter` creates the six examination-center tables, constraints and
indexes. `0023_examcenter_bank` seeds 13 categories, 124 paper blueprints and
the unique tagged bank; its input is the verified center content plus the
curated files in `learning/content/examcenter_v1/` (matching, extra listening,
speaking, corrections, arrangements and short answers). `0024_examcenter_audio_paths`
widens the bank's audio URL/base fields to 400 characters for bundled media
paths. The seed is idempotent and validates all blueprints before writing;
rerun it with `python manage.py import_exam_center`. Rows from seed-managed
source prefixes that are no longer produced are marked inactive rather than
deleted, preserving old attempt snapshots. Reversing the data migration keeps
the tables and rows.

`0018_listening` and `0019_listening_bank` add a listening track per
independent assessment. Preserve `listening_v1.txt`, `listening_times_v1.json`
and `listening_questions_v1.txt` in `learning/content`. Transcript cues
include speaker, accent and start time. `Question.audio_url` identifies
the evidence segment with a media time fragment. Submitted choices and
typed responses share the reading assessment grader, with separate
listening history and no CEFR clearance.

`0016_speaking` and `0017_speaking_lessons` add speaking lessons and
private sessions. Keep `learning/content/speaking_v1.txt` with migration
history. The lesson stores example pairs and three prompts in JSON.
Account sessions store a UUID, the lesson, an ordered list of transcript
and feedback turns and a last-update time. The UUID identifies a session;
access also requires ownership. Guests use their Django session until
registration. No recording data is stored in these models.

`0014_writing` and `0015_writing_tasks` add writing assignments and saved
versions. Keep the original `learning/content/writing_v1.txt` with the
migrations. Each `WritingEntry` stores one version, its timestamp, word
count and JSON feedback (empty for drafts). Authenticated lookups are
scoped to the user. Guest writing remains in the database-backed session
until registration or session expiry. Writing text and feedback are
private user data; protect database backups accordingly.

`0012_reading_papers` and `0013_reading_bank` import the frozen
`learning/content/reading_v1.txt` pack. Each reading paper owns an
independent assessment with a null path key. `ExamQuestion.section`
selects the interaction. Questions use a separate exercise on an existing
reading lesson. `Answer.match_text` holds option rationales for matching
and multiple choice. For written items, correct answer rows list accepted
variants and `ExamResponse.text` holds the learner's response.

`0008_grammar_guides` and `0009_grammar_library` add the reference model
and seed the [grammar pack](GRAMMAR.md). Grammar exams have no `path_key`
and cannot confer CEFR clearance. Reversing the content migration preserves
the bank and submitted work. Back up before rolling back schema migrations.

Reversing `0003` reconstructs legacy completions and retains the new tables.
Rolling back `0002` drops them, losing information the legacy schema cannot
represent. Restore a backup for a full rollback.

`python manage.py test` runs isolated CRUD, ownership, integrity, rollback,
upgrade and regression tests. The scale fixture adds 300 lessons and
3,000 questions. A guest practice page uses four queries and a page of
questions with answers uses two. Production concurrency remains untested.
