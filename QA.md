# English Mastery — QA and integration report

Review date: 28 December 2026. Local environment: Windows, Python 3.14,
Django 5.2.20, SQLite and headless Chrome. See [setup and commands](README.md#local-setup-windows-powershell).

**Final result:** `python manage.py test -v 1` passed 107 of 107 tests in
88.328 seconds. The final Chrome layout pass checked 60 rendered pages at
three widths (180 combinations), with no remaining document-width overflow
or failed theme and drawer checks in that sample.

## Scope and evidence

The Django suite creates an isolated database from migrations. The additional
route and browser checks used a separate in-memory copy of the local database
and a temporary learner. No QA learner or examination attempt was written to
the live database. The development server stayed off.

Project checks covered Python parsing and compilation, all 56 Django templates,
CSS file references, rendered local assets, application JavaScript and the
database. The route sweep followed redirects with Django's test client across
975 local URLs, including filters, study links, all paper and word detail
routes and generated navigation. It found no unresolved routes, failed final
responses or missing checked assets or anchor targets. A locked lesson
redirecting to its prerequisites is expected. External links, every possible
parameter combination and every admin workflow were outside this sweep.

## Completed and tested

| Area | Evidence and boundaries |
| --- | --- |
| 1–3. Accounts, database, persistence | Registration, invalid credentials, sign-in, POST logout, guest transfer, private records, constraints, rollback and legacy migration. The new persistence test refreshes the dashboard and signs back in with a fresh client. It checks XP, streak, next lesson, goal, name, note, writing draft, speaking transcript, IELTS draft and a timed mock answer. Anonymous access to those saved attempts is rejected. |
| 4–6. Dashboard, CEFR and unlocking | Profile goals, recommendations, recorded activity, A1–C2 progression, 23 checkpoints, direct requests to locked lessons, placement and level challenges. Added owned links to the latest submitted Examination Center paper and IELTS mock, including pending ratings. |
| 7–9. Grammar, vocabulary and flashcards | Checked lesson fields and question keys, 45 guides, 120 vocabulary entries, search, filters, cards, quiz, matching, spelling, challenges, review scheduling and replay. Chrome exercised reveal and rating. Four sentence-choice items now display a meaningful instruction. |
| 10–13. Reading, writing, speaking and listening | Tested grading and review on all 18 reading papers and 18 listening tracks, 18 writing assignments with local sample checks, and 18 speaking lesson pages. Tested drafts, revisions, transcript turns and private histories. Checked bundled audio references. Chrome exercised template insertion and word counts. Microphone coverage used a simulated device. |
| 14–15. XP, achievements and streaks | First completion, repeated submission, badge eligibility, guest transfer, daily and weekly bonuses, hearts, correction intervals, streak gaps and UTC date changes. |
| 16–17. Examinations and scoring | Checked 13 categories, 124 fillable blueprints and 1,407 active bank records. Submitted 5- and 100-question grammar papers. Checked all 1,389 active objective items against their stored answers and blanks. Tested snapshots, timers, expiry, review, placement, ownership and XP. Writing uses a provisional rubric. |
| 18. AI tutor | Added a signed-in, consent-based question form backed by the existing provider client. Tested private history, escaping, rate limiting, missing consent, invalid provider data and successful replies with a mocked provider. Each question stands alone. |
| 19–20. IELTS | Both preparation tracks, objective keys, draft versions, sample feedback, both full mock routes, individual sections, deadlines, weighted bands, pending delivery ratings, comparison and ownership. Mocked optional provider success and failure. Added PCM WAV validation before upload to the provider. |
| 21. Layout and controls | Checked rendered pages at 320, 390 and 1366 pixels in Chrome, including dark/light theme switching and mobile navigation. Populated history exposed a narrow-screen overflow; the score and action now wrap below the attempt title. Tested word-bank selection/clear, incomplete matching and autosave with a simulated browser response. Django tests cover the real save endpoint separately. |
| 22–23. Errors and security | Invalid requests, duplicate submissions, CSRF rejection, cross-account access, template escaping, unavailable AI and missing audio fallback. SQLite integrity returned `ok` and foreign-key checking returned no violations. Django checks, migration consistency, package dependency checks and dry-run static collection passed. This was a defensive application review. |
| 24. Performance | Replaced loading every bank model and related category object with one projected query. Verified equivalent metadata. Seven local runs per implementation gave median times of 336.6 ms before and 24.86 ms after. The populated dashboard used 24 queries in the route sweep. New tests bound dashboard queries and require one bank metadata query. These are local measurements, not production throughput guarantees. |

## Additional fixes

- Category count and best-score meter now use stored data. An older personal
  best remains visible after eight newer scores. The database calculates the
  maximum across the full eligible history.
- A shared exam recording now starts at the beginning even when questions
  are shuffled. Review retains individual evidence timestamps.
- Exam autosaves are serialized in the browser. A conditional database update
  prevents a stale save reopening a submitted attempt. Expiry grades the
  latest committed draft under the submission lock. Partial matches no longer
  count as complete. Clearing a sentence resets its word buttons.
- The sign-in page explains that guest Examination Center attempts transfer
  on login. Other guest learning records transfer on registration only.
- The content check found no empty published lesson fields, no published
  lessons without exercises and no repeated full lesson content. The title
  “Past continuous” belongs to distinct path and reference lessons. Repeated
  headings refer to different texts. Capitalization exercises intentionally
  include alternatives differing only by case.

## Incomplete verification and recommended next steps

1. **Provider and device acceptance:** test the configured OpenAI models
   with consented examples and realistic audio lengths. No live provider
   requests, physical microphone quality checks or speech-recognition accuracy
   tests were performed. Check real phones, Safari and Firefox, assistive
   technology, permission denial, slow networks and long uninterrupted runs.
2. **Content quality:** stored-key tests detect grading inconsistencies.
   They cannot establish the linguistic correctness of every answer or spot
   all paraphrased duplicates. Arrange independent review of question evidence,
   accepted variants, lesson levels and original scripts. Each IELTS track
   currently has one fixed mock form. Local and AI bands are practice estimates;
   pronunciation requires learner ratings or optional audio review.
3. **Operations:** before public release, configure production secrets,
   HTTPS, shared rate limiting, password recovery, backups and restore drills,
   upload limits, monitoring and guest-data retention. `check --deploy` with
   debug off, a temporary key and HSTS enabled reported W005 and W021 for
   subdomain HSTS and preload. Leave these off until the domain owner verifies
   all subdomains and accepts the preload commitment. No deployment was made.
4. **Scale and automation:** run multi-user load tests against the intended
   production database. SQLite serializes writers. Add real-browser end-to-end
   checks to CI, including expired sessions, delayed autosaves and populated
   histories. Current offline browser checks are a point-in-time sample.
