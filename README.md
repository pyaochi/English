# English Mastery — CEFR learning path

**[Open the website on GitHub Pages](https://pyaochi.github.io/English/)**

The browser edition uses `index.html`, relative assets and hash navigation.
It includes the learning path, workshops, practice exams, reading, writing,
speaking prompts, listening recordings, IELTS reading workshops and word bank.
Scores, XP, settings and drafts stay in this browser's local storage. Clearing
site data removes them. Avoid entering sensitive information on shared devices.
Answers are visible in the public bundle, so tests are for self-study only.
Accounts, synced progress, AI feedback and full timed IELTS mocks use Django.

- [Grammar guides](https://pyaochi.github.io/English/#guides): 45 guides with
  two application cards each. The [grammar deck](https://pyaochi.github.io/English/#cards)
  includes these 90 cards and 131 topic cards.
- [CEFR pathway](https://pyaochi.github.io/English/#path): all 138 lessons have
  an extra task and a worked response. Try the task before opening the solution.
- IELTS reading practice: six [General Training](https://pyaochi.github.io/English/#ielts/general)
  and six [Academic](https://pyaochi.github.io/English/#ielts/academic) workshops
  with 58 questions and evidence-based explanations. These are short practice
  activities and do not award official IELTS scores.

To refresh the Pages curriculum after importing content, run
`python manage.py export_pages` against a clean curriculum database. Review
and commit `static/pages-data.js` alongside the content and any new recordings.
Publish `main` from the repository root. Never publish the SQLite file or keys.

[Installation](#local-setup-windows-powershell) · [Configuration](#environment-variables) · [QA and integration report](QA.md)

The foundation runs as one server-rendered Django 5.2 LTS application. It includes
account registration, sign-in, POST sign-out, guest sessions, saved progress,
responsive navigation, light and dark themes, private bookmarks and notes,
and a progressive [CEFR curriculum](CURRICULUM.md) with 138 lessons.
The [Grammar Learning Center](http://127.0.0.1:8000/grammar/) adds 45
independent lessons across A1–C2 with 675 guided practice and test items.
Search the reference library by keyword, CEFR level or topic. Each guide
includes examples, common errors, an application task, a short quiz and
a ten-question assessment. The expansion adds an independent exercise,
worked answer and recap to each guide. See [grammar content notes](GRAMMAR.md).
The dashboard recommends a lesson and shows progress, daily XP, streaks,
weekly activity, achievements, recent results and IELTS bands. The profile
menu and level selector open `/profile/` for name, native language, current
CEFR level and daily XP preferences. Guests can save preferences to their
session and carry them into a new account.

The sidebar opens course and skill lists, progress, practice, exam and
IELTS result histories, recent tutor conversations, library and settings.
CEFR quick checks, checkpoints, placement and level exams use server-side
grading. The Examination & Assessment Center adds timed practice papers,
automatic objective scoring and provisional local writing feedback. Official
writing band estimates remain later work.

## Expansion packs

After migrations, install the reviewed packs with `python manage.py import_expansion`.
Use `--dry-run` to roll back changes or `--series course --level A1` to
select a batch. See [the expansion ledger](EXPANSION.md) for totals and
remaining work. `/workshops/course/` contains independent lessons; the
reading, listening and IELTS centers link to supplementary practice.
Signed-in learners can open `/insights/` for performance and recommendations.
Active minutes are an estimate based on focused study pages and recent
interaction. No keystrokes, transcripts or page URLs are sent by the timer.

## Vocabulary development

The [word bank](https://pyaochi.github.io/English/#vocabulary) and
[vocabulary flashcards](https://pyaochi.github.io/English/#cards/vocabulary)
share 2,000 unique entries. Filter the deck by CEFR level or choose a study
set of up to 50 words. Each entry in the word bank links to its card.
See [sources and licences](static/word-credits.txt) for attribution.
CEFR levels and automatically matched examples are study aids subject to review.

The Django [Vocabulary Center](http://127.0.0.1:8000/vocabulary/) includes
the same words and phrases in 65 collections after expansion. Search or filter
before starting flashcards, quizzes, matching, spelling or word scrambles.
Pronunciation uses British IPA for the original material and American IPA
for the Lexicon collections, with approximate pronunciation guides. Listen
uses the browser's speech synthesis and depends on installed voices.
Some entries give contextual contrasts where no direct antonym exists.

Save an entry or add a note to start reviewing it. Missed words are due
again today. Successful reviews schedule the next review after 1, 3, 7,
14, 30 and then 60 days. Repeating a success on the same day does not
advance the interval. Two successful stages clear the difficult flag.
The five-item daily challenge resets at midnight UTC. Guests can transfer
notes, review schedules and attempt records by registering.

Migrations 0010 and 0011 install the schema and import `learning/content/words_v1.txt`.
Keep that file and `learning/content/word_notes_v1.txt` (migration 0033)
with migration history. Import `learning/content/plus/words` with
`python manage.py import_expansion --series words`.
Run `python manage.py test learning.test_vocabulary learning.test_expansion`
to check content, scoring, scheduling and privacy.

## Reading comprehension

The [reading library](https://pyaochi.github.io/English/#reading) includes
500 exercises and 2,042 scored questions: 18 original papers and 482 reading
workshops. The four IELTS workshops are counted separately. New A1–A2
activities use everyday texts. B1–C2 archive questions use historical
Wikipedia excerpts via SQuAD 1.1, adapted under [CC BY-SA 4.0](static/reading-credits.txt).
Archive levels are estimates. Automated checks establish evidence locations,
not the accuracy of every source sentence or the suitability of every alternative.

The [Reading Comprehension Center](http://127.0.0.1:8000/reading/) offers
18 original passages, 114 questions and ten worked reading strategies.
Each level from A1 to C2 includes a short (3 questions), medium (6) and
long (10) assessment. Lengths are relative to the level. News, research
and historical scenarios are original teaching examples. The levels are
study recommendations; scores do not award CEFR certification.

Search the text or filter by level and length. Use the strategy panels
before reading and the answer review after submitting. The nine formats
cover multiple choice, True/False, True/False/Not Given, Yes/No/Not Given,
matching headings and information, sentence and summary completion, and
short answers. Written answers use passage wording and accepted variants;
the grader ignores case, extra whitespace and common final punctuation.
The review explains the evidence and each alternative.

Each paper shows the latest five attempts. The library shows personal
best scores. Register to transfer guest attempts. The original course
lessons remain available under `/reading/lessons/`. Run
`python manage.py test learning.test_reading` for focused checks.

## Writing development

Open the [Writing Development Center](http://127.0.0.1:8000/writing/) for
300 guided assignments after expansion, also available in the [public writing
library](https://pyaochi.github.io/English/#writing). The new tasks include
short replies, reports, proposals, evidence analysis and literary writing.
Migration 0034 adds grammar notes, sample analysis and review criteria to the
18 original tasks. Keep `learning/content/writing_notes_v1.txt` with it.
The original course
lessons are linked under `/writing/lessons/`. Each assignment includes
instruction, a task, a template, vocabulary guidance, a worked correction
and an original sample. The editor starts with the latest version. Open
an older version in **My writing history** to edit a copy.

Save draft and Get feedback each create a new version. The tracker compares
reviewed versions of the same task, excluding unreviewed drafts. Local
feedback checks common English patterns, repetition, linking expressions,
paragraph and sentence lengths, and topic cues. It offers revision prompts
for meaning and structure. A low flag count does not establish accuracy,
coherence or relevance. Guest versions transfer on registration; signing
into an existing account clears guest work. Review before closing the
page or save explicitly; unsaved edits are not retained.

### Optional AI review

The default review stays on the Django server. To enable additional
feedback for signed-in users, set `WRITING_AI_KEY` in the server environment
and restart Django. `WRITING_AI_MODEL` defaults to `gpt-4.1-mini`; choose
a Chat Completions model supporting JSON object output. Only **Send to
OpenAI for review** transmits the current response, CEFR level and task.
API charges and provider retention policies may apply. The request sets
`store` to false. Keep keys out of source control and confidential text
out of requests. A failed request falls back to the saved local review.
The per-account cooldown uses Django's cache; use shared caching and
provider spending limits for multi-worker deployments.

Run `python manage.py test learning.test_writing` to test content, feedback,
version ownership, registration and mocked provider responses.

## Speaking and pronunciation

Open the [Speaking & Pronunciation Center](http://127.0.0.1:8000/speaking/).
The [public speaking catalogue](https://pyaochi.github.io/English/#speaking)
has 300 three-turn exercises, 50 per CEFR level. Choose from
[71 pronunciation drills](https://pyaochi.github.io/English/#speaking/drills)
and [229 conversations](https://pyaochi.github.io/English/#speaking/talk).
Each turn offers a model and a coaching tip. On supported browsers, record
and replay up to 90 seconds per turn. Audio stays on the activity page and
is discarded when you leave. GitHub Pages tracks self-review locally.
Transcript checks, dictation and optional AI feedback below require Django.

Pronunciation drills include the alphabet, phonics, sound contrasts, syllables, stress,
intonation and linking. Guided conversations include introductions, café
orders, opinions, storytelling, workplace updates, speeches, interviews
and negotiation. Course lessons remain at `/speaking/lessons/`.

- **Listen** uses device speech synthesis. Choose a preferred British or
  American voice and speed. Installed voices vary. Synthetic speech may
  not reproduce the intended focus or melody; follow the printed cues.
- **Record** uses `getUserMedia` and `MediaRecorder` on HTTPS or localhost.
  Allow microphone access, speak for up to 90 seconds, then stop and
  replay. The recording stays on the page until replaced, discarded or
  navigation. No audio is uploaded to Django.
- **Dictate** is a separate microphone take using `SpeechRecognition`
  or `webkitSpeechRecognition`. The browser may use a remote speech
  service. Review the editable transcript before submitting. Type your
  response if recognition is unavailable.
- **Check response** compares the transcript with the target in drills.
  Conversation turns use local English checks, model expressions and
  prepared follow-ups. Recognition errors can affect feedback. Text
  comparisons cannot measure accent, pitch, stress or sound accuracy.
- **AI conversation** is optional for signed-in conversation practice.
  Set `SPEAKING_AI_KEY` on the server and restart Django. The default
  `SPEAKING_AI_MODEL` is `gpt-4.1-mini`. Use a Chat Completions model
  with JSON output. Clicking **Send to OpenAI** sends this session's
  dialogue text and lesson context for corrections, natural alternatives,
  speaking tips and a tailored next question. Provider fees and policies
  apply. The server sets `store` to false and uses a five-second cache
  cooldown per user. Missing or invalid replies fall back to local checks.

Each submitted turn saves the text and feedback privately. Finish all
three turns for completion. Registration transfers guest sessions to a
new account. Run `python manage.py test learning.test_speaking` for
coverage of drills, conversations, ownership and simulated AI responses.

## Listening comprehension

The [Listening Comprehension Center](http://127.0.0.1:8000/listening/)
links to 18 original tracks and 282 supplementary workshops across A1–C2.
The [public listening catalogue](https://pyaochi.github.io/English/#listening)
has 300 exercises with transcripts and 1,216 questions (90 original and
1,126 supplementary). The workshops use bundled synthetic WAV recordings.
The separate [course catalogue](https://pyaochi.github.io/English/#course)
has 100 workshops per level, each with five practice and ten assessment items.

For the 18 original tracks in Django:
Search by topic or filter by level and accent. The news, interviews and
lecture scenarios are teaching materials. The voices are synthesized.
All MP3s are bundled under `static/listening/`, so playback requires
neither an API key nor installed speech voices. Serve these files with
the other static assets. See [voice credits](static/listening/credits.txt).

The player supports pause, replay, five-second rewind and speed selection
from 0.5× to 2×. Expand the transcript to follow the active segment or
select a timestamp. After submitting, use **Replay evidence** beside
each explanation. Typed answers accept the listed variants, ignoring
case, repeated spaces and common trailing punctuation. Results are
private, and guest attempts transfer at registration. Existing CEFR
lessons are available under `/listening/lessons/`.

Run `python manage.py test learning.test_listening` for the focused suite.
The optional offline tool `tools/render_listening.py` uses `piper-tts==1.9.2`
and `lameenc==1.9.0` in a separate build environment. Its argument is a
folder with medium Piper models and their accompanying JSON configs:
`lj.onnx` (en_US-ljspeech), `alba.onnx` (en_GB-alba) and `north.onnx`
(en_GB-northern_english_male), each with a `.onnx.json` companion.
It regenerates MP3s and timing metadata. Keep deployed migration inputs
frozen; use a new data migration for revised scripts or timestamps.

## Examination & Assessment Center

Open the [Examination & Assessment Center](http://127.0.0.1:8000/exam-center/)
for 13 categories, 124 ready blueprints and 1,407 active bank questions before expansion.
It is separate from the official pathway examinations and never awards CEFR
credit, unlocks a unit or changes your level.

| Category | Practice blueprints |
| --- | --- |
| Grammar, Vocabulary, Reading, Writing, Speaking, Listening, Sentence construction, Spelling, Mixed English proficiency | 5, 10, 15, 20, 30, 50, 75 and 100 questions |
| CEFR placement | 30, 50, 75 and 100 questions |
| Level assessments | 20, 30, 50, 75 and 100 questions for each of A1–C2 |
| Mastery examinations | 50, 75 and 100 questions for each of A1–C2 |
| Module assessments | No practice papers; these are completed through official Learning Path checkpoints at `/path/` |

Placement simulations recommend a starting level from A1 to C2 and link to the
official placement test at `/assessment/placement/`. Level and mastery mocks
link to the official level examination at `/assessment/<level>/`. Module
assessments have no practice papers because they are completed through official
Learning Path checkpoints; the catalog explains this and links to `/path/`.

* **Formats.** Multiple choice, fill in the blank, matching, true/false,
  sentence correction, word arrangement, short answer, reading comprehension,
  listening comprehension and extended writing. Listening items use the bundled
  MP3 recordings. Matching items are scored all-or-nothing and reviewed part by
  part. Typed answers accept listed variants while ignoring case, repeated
  spaces and common final punctuation.
* **Blueprint and snapshots.** Each attempt draws a fresh random selection that
  honours its category blueprint and question capacities. The shuffled choices,
  answer key, passage, audio reference, points and rubric are copied into the
  attempt's own snapshot, so later bank edits cannot change a submitted result.
  Retakes draw new questions.
* **Timers and autosave.** The server sets the deadline at start. Answers save
  automatically to a draft in the browser's session-owned attempt. Submitting
  early locks the attempt. If time runs out, the saved draft is graded on the
  next request; answers posted after the deadline are ignored.
* **Scoring and review.** Objective questions are graded immediately, with
  explanations and accepted answers in the review. Extended writing is scored
  0–5 against a transparent local rubric covering the length target, mechanics,
  organisation, vocabulary variety and sentence development. This is provisional
  practice feedback, not a certified IELTS band. Placement papers also report
  the recommended level.
* **History and report.** Submitted attempts feed a private Attempt History
  (filter by category and result), per-paper bests, a retake action and a
  Performance Report by category, format and skill, with a trend list.
* **Rewards and safety.** The first pass of each paper awards 15 XP once; failed
  self-contained grammar items are added to the mistake-review queue. Practice
  results never replace official checkpoints or level exams. Guest attempts are
  bound to a session token and are claimed by the account after registration or
  sign-in; another browser or account gets not-found rather than access.

The bank is built from the verified Grammar, Vocabulary, Reading, Writing,
Speaking and Listening content plus curated matching, listening-extension and
short-answer items. `python manage.py import_exam_center` reruns the idempotent
seed and validates every blueprint before writing. A seeded question no longer
produced by the seed (`question:`, `vocab:`, `vocab-spell:`, `curated:` and
`writing:` sources) is retired with `active=False` instead of deleted, so old
attempt snapshots stay readable. Hand-authored bank rows are left untouched.
Migrations 0022–0024 install the schema, seed the catalog and bank, and extend
audio paths to 400 characters.

Run `python manage.py test learning.test_examcenter` for focused coverage of
blueprints, validation, seeding, grading, ownership, timers, autosave, rewards,
reports and page rendering.

## IELTS Preparation Center

Open `/ielts/` for Academic or `/ielts/general/` for General Training. The
independent practice sets use shorter texts and recordings than a full test.
The shared Listening set and each track's Reading set have 40 questions with
evidence and raw marks. The tour uses a local synthesised voice in
`static/willow-field.wav`; the other recordings use the listening library.
Deploy these files with the other static assets.

Writing includes seven visual tasks, three letters and five essay types.
Compare estimated band examples in the line graph, formal letter and opinion
workshops. Speaking includes interview and discussion questions and two cue
cards. Record and replay locally over HTTPS or localhost. Only submitted
text is stored. Timers are optional pacing aids and reset on navigation.
Save a draft explicitly before leaving. Registration transfers guest work;
existing accounts open their own histories.

The guides explain [IELTS scoring criteria](https://ielts.org/take-a-test/your-results/ielts-scoring-in-detail).
Local writing checks and speaking self-review do not issue bands. Existing
IELTS results remain on the overview. Run `python manage.py test learning.test_ielts`
to check content, answer keys, submissions and ownership.

## Full-length IELTS mock examinations

Open **Timed mock exams** from IELTS Preparation, or go to
`/ielts/academic/mock/` or `/ielts/general/mock/`. Each track has one
fixed form. Single-skill attempts use the same sections as the full exam.
Practice familiarity can raise retake scores. The material is independently
authored and has not been calibrated by IELTS.

| Skill | Time | Contents |
| --- | --- | --- |
| Listening | 30 min | Four original recordings, 40 questions, one playback with a two-minute check |
| Reading | 60 min | 40 questions across three extended texts (2,173 Academic or 2,182 General Training words) |
| Writing | 60 min | A data report or letter, then an essay worth twice as much |
| Speaking | 13 min | Interview, timed preparation and long turn, follow-up and discussion |

Start each skill on its instruction screen. The server clock continues while
the tab is closed. At expiry the server marks the last saved answers on the
next request. Use one tab, check the save indicator and submit before leaving.
Allow audio playback before Listening; if blocked, press **Enable audio**
immediately. Playback follows elapsed test time. Speech synthesis and
dictation depend on browser support. A browser speech service may process
dictation remotely. Recording requires microphone permission on HTTPS or
localhost. Download your local WAV before navigating away.

Reports show answer keys, strengths, review priorities and previous scores
for the same track and mode. Listening and Reading use approximate raw-score
conversions. Writing uses word count, topic cues and language patterns.
For local Speaking scores, type or dictate a transcript and rate fluency
and pronunciation using the descriptors. An empty transcript scores zero
locally. Local language estimates are limited to 8 and can miss errors,
misjudge relevance and reward superficial features. The full result uses
the four skill bands with nearest-half rounding. Treat it as a practice
estimate only.

Optional AI review for signed-in users uses `WRITING_AI_KEY` and
`WRITING_AI_MODEL` for both writing tasks, or `SPEAKING_AI_KEY` and
`IELTS_AUDIO_MODEL` (default `gpt-audio`) for an interview WAV up to
25 MB. Configure a compatible OpenAI Chat Completions model and restart
Django. The report asks for explicit consent before sending the selected
material and prompts. Provider charges, limits and retention policies apply.
A valid estimate replaces that skill's score and recalculates the overall
band. An invalid response leaves the previous result intact. No uploaded
audio is saved to the attempt. Set appropriate upload limits, shared cache,
timeouts and spending controls in deployment.

Run `python manage.py test learning.test_mock` for the simulator tests.
`tools/render_mock.py` accepts the same offline voice folder as
`tools/render_listening.py`; keep `mock1.mp3` through `mock4.mp3` and
`mock_times.json` together. See [voice credits](static/listening/credits.txt).

## Challenges and rewards

Open [Challenges](http://127.0.0.1:8000/quests/) for the daily and weekly
goals, mistake review, heart preference and reward history. Every 100 XP
raises the experience level. CEFR access depends on graded path checks,
unit exams and optional placement or level challenges.

* A correct new lesson earns 10 XP. Completing two in a UTC day adds 5;
  each tenth completion adds 15. Passing a unit checkpoint adds 20 once.
* A first perfect result for each graded exam or quiz adds 5 XP. The
  daily vocabulary round awards 10 for at least four correct and another
  5 for a perfect score. Self-rated flashcards award no XP.
* Learn on three separate days in a Monday–Sunday UTC week for 20 XP.
  A new lesson, first exam pass, successful daily vocabulary round or
  first successful delayed recall at a stage counts toward the streak.
* Missed path checks and graded exam items enter the correction queue.
  Correct the answer, then retrieve it after 1, 3 and 7 days for 3 XP
  per new stage. A miss restarts the intervals without resetting rewards.
  Optional hearts start at five daily. Incorrect path checks cost one;
  correct queued reviews restore one. Turn hearts off at any time.

Run `python manage.py test learning.test_game` for focused reward tests.

## AI Tutor

At `/tutor/`, signed-in learners can ask one English question per request.
For each submission the consent checkbox authorizes sending up to 1,500
characters to OpenAI. The request includes no prior conversation history.
The five latest successful exchanges are displayed privately. The server
requests `store=false`; check provider billing and retention before enabling.
The default cache limits requests to one per account per 30 seconds per
process. Invalid responses leave history unchanged. Without a tutor key the
page offers saved conversations and practice lessons.

## Local setup (Windows PowerShell)

Tested with Python 3.14. Run these commands from the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py migrate --check
.\.venv\Scripts\python manage.py import_expansion
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
```

Visit http://127.0.0.1:8000/. Start learning as a guest or use the account
menu to register. No seed accounts, API keys or Node build are required.
For the content editor at `/admin/`, create a staff administrator with
`.\.venv\Scripts\python manage.py createsuperuser`. See the
[database architecture](DATABASE.md) for the schema, migration and CRUD rules.

On macOS or Linux use `python3 -m venv .venv` and `.venv/bin/python`
in place of the Windows interpreter path. Stop the development server with
Ctrl+C. `migrate` creates `db.sqlite3` and imports the bundled curriculum
and exam bank on first use. No separate database service or fixtures are
required. Keep `learning/content/` and `static/listening/` with the app.
Before upgrading an existing installation, stop all writers, back up the
database and keep the secret key secure. Run `showmigrations learning`,
`migrate --plan`, then `migrate` and `migrate --check`. Never reset an
existing learner database to rerun setup.

## Environment variables

Django reads process environment variables at startup. No `.env` loader
is included. For example, `$env:DJANGO_HOSTS = "localhost,127.0.0.1"`
sets the value for subsequent commands in the current PowerShell session.
Use a secret manager for credentials and restart after changing settings.

| Variable | Default / purpose |
| --- | --- |
| `DJANGO_DEBUG` | `1` for local development. Set `0` for deployment. |
| `DJANGO_SECRET_KEY` | Local debug mode generates `.dev-key` if omitted. Required with debug off. |
| `DJANGO_HOSTS` | `localhost,127.0.0.1,[::1]`; set exact comma-separated deployment hosts. |
| `DJANGO_HSTS_SECONDS` | `0`; positive seconds only after verifying HTTPS. Ignored in debug mode. |
| `TUTOR_AI_KEY`, `TUTOR_AI_MODEL` | Optional tutor key; model `gpt-4.1-mini`. |
| `WRITING_AI_KEY`, `WRITING_AI_MODEL` | Optional writing review and mock essays; `gpt-4.1-mini`. |
| `SPEAKING_AI_KEY`, `SPEAKING_AI_MODEL` | Optional speaking transcript feedback; `gpt-4.1-mini`. |
| `IELTS_AUDIO_MODEL` | `gpt-audio`; uses `SPEAKING_AI_KEY` for supplied interview WAVs. |

## Development checks

```powershell
.\.venv\Scripts\python manage.py check
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
.\.venv\Scripts\python manage.py collectstatic --dry-run --noinput
.\.venv\Scripts\python manage.py test learning.test_integration
.\.venv\Scripts\python manage.py test
```

Tests use an isolated database. They cover navigation, validation, session
transfer, account isolation, duplicate submissions, streaks, completion,
invalid methods and CSRF rejection. For a manual smoke test, complete an
activity, refresh, register, sign out and back in, then review the same
activity. XP should increase only once. Test the drawer below 961px and
toggle the theme before refreshing.

## Design decisions

- `mastery/` contains Django settings and URL routing. `learning/` contains
  views, content definitions, data models, migrations and tests. Templates
  share `base.html` and reusable partials. CSS, JavaScript, original SVGs,
  Lucide icons and Plus Jakarta Sans are served locally from `static/`;
  licenses are included. Theme preference stays in browser local storage.
- Django's authentication forms validate usernames and passwords. Passwords
  are hashed by Django. Database sessions and CSRF middleware protect writes.
  Guests use Django's session expiry (default 14 days after last modification).
  Registration imports guest completions transactionally. Signing into an
  existing account replaces guest progress with saved account data, except
  for Examination Center runs, which transfer on either login or registration.
- `learning/catalog.py` defines skill and navigation labels. `Lesson` holds
  study content. `LessonProgress` is unique per user and lesson. A first completion
  earns 10 XP. Streaks count consecutive UTC learning dates ending today
  or yesterday. Repeating a lesson preserves its original date and XP.
  The CEFR path requires a correct quick-check response. Listening
  uses browser speech synthesis where available, with a transcript fallback.
- SQLite keeps local setup small. Keep `db.sqlite3` and `.dev-key` private
  and out of source control. Avoid syncing a live database or secrets between
  devices, especially when working in a OneDrive folder.

## Deployment boundary

This is a development setup. Before serving real users, set `DJANGO_DEBUG=0`,
`DJANGO_SECRET_KEY` (a strong random secret from a secret manager) and
`DJANGO_HOSTS` (comma-separated hostnames). With debug disabled the server
requires a key, redirects to HTTPS and sets secure cookies. Configure TLS
and trusted proxy handling, a production WSGI/ASGI server, static file
hosting (`manage.py collectstatic`), monitoring, authentication rate limits,
account recovery, database backups and session cleanup (`clearsessions`).
Plan PostgreSQL for concurrent writers. Run `manage.py check --deploy`
under the deployment settings before release.

## Next phases

1. Expand authoring workflows and course coverage across the six skills.
2. Extend performance reports for placement and examinations.
3. Add further independent mock forms and validate estimates against examiner ratings.
4. Expand AI tutoring, feedback and personalized practice.
