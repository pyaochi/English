# CEFR learning path

Open `/path/` to start A1, browse any level, take the placement test or
challenge a level. The dashboard links directly to the next required step.
The path uses published curriculum order. Navigation and direct requests
use the same access checks in `learning/pathway.py`.

| Level | Course | Units | Lessons |
| --- | --- | ---: | ---: |
| A1 Beginner | English Foundations | 8 | 48 |
| A2 Elementary | Everyday Independence | 3 | 18 |
| B1 Intermediate | Connected English | 3 | 18 |
| B2 Upper Intermediate | Confident Communication | 3 | 18 |
| C1 Advanced | Advanced Discourse | 3 | 18 |
| C2 Proficiency | Precision and Style | 3 | 18 |

A1 covers introductions, family, home, routines, food and shopping, travel,
present and past actions, plans and invitations. Each unit includes grammar,
vocabulary, reading, writing, speaking and listening. Later courses move
from everyday decisions and storytelling to evidence, register, argument
and implicit meaning.

## Progression

1. Read the explanation, study the model and perform the practice task.
   Listening uses browser speech synthesis with a transcript. The speaking
   and writing tasks are self-guided. Each lesson requires a correct answer
   to a three-option quick check. A first completion earns 10 XP; reviews
   earn no additional XP. Existing completions remain valid.
2. Finish all six lessons to take the unit checkpoint. Five of six answers
   must be correct. A1 uses fresh questions; A2–C2 revisit the unit checks.
3. After the last checkpoint, take the ten-question level exam. A score of
   8/10 earns credit for the level and all earlier levels. A level challenge
   uses that same exam without requiring prior lesson completion.
4. Placement is optional. It contains three separate questions per level.
   Credit extends through consecutive perfect sections starting at A1,
   stopping at the first miss. Later answers still appear in the review.
   Placement is a short study recommendation, not a validated CEFR examination.
5. Attempts can be repeated. A lower result cannot revoke earned credit.
   Skipped lessons remain available for review; their completion counts,
   badges and XP reflect actual work only. Profile level is self-reported.

Guest completions and assessment submissions stay in the database-backed
session. Registration transfers them to the new user. Signing into an
existing account loads that account's history instead. Signed-in submissions
store attempts, per-item choices, scores and clearance in a transaction.
Only submitted attempts are saved; elapsed time is not measured.

## Extending the pack

`learning/content/v1/` is frozen input for migrations 0006 and 0007. Keep
these files available for fresh installs. Create a versioned pack and new
migration for later releases. A level file uses `#Module|Unit` followed by
six rows in skill order. Each row contains title, concept, example, prompt,
correct answer and two distractors, separated by `|`. `tests.txt` contains
three placement and ten mastery items per level. `a1_checkpoints.txt` holds
practice tasks, independent checkpoint questions and explanations.

For path units, attach a unique checkpoint examination to the unit and
assign a stable path key. Each seeded lesson has a Quick check exercise
with its practice question at position 1. Use one correct answer per item.
Units without a checkpoint are for independent reading and study. Keep
published identifiers and used assessment items stable. Use new questions
for revised tests so earlier responses remain interpretable.
