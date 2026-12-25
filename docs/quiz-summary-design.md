# Design note: parts, pausing, the Quizzes and Review sections, and the end-of-part summary

Status: **decisions made at review on 2026-12-23, nothing built.** It replaces the earlier 15-minute single-timer idea in roadmap item 2. Items marked *proposed* have not been confirmed.

## The idea in one paragraph

A student reviews their material at their own pace. Notes become a quiz made of **parts of 5 questions**. The student can pause at any time and come back. The dashboard has a **Quizzes** section (every open quiz and the task it came from) and a **Review** section (topics to go back over, with a button to reattempt). Quizzes and reviews expire, but the student can always export a plain text self-quiz document first.

## Quiz size: parts of 5, no time estimates

- A **part is always 5 questions.** A quiz is as many parts as the notes support, shown as "Part 1 of 8". Notes with 7 ideas give one part; leftover ideas stay "not tested". Notes with fewer than 5 ideas give one short part with however many there are.
- **No time estimate and no fixed time limit.** Time depends on the student and on question type (a math problem takes longer than recall), and we have no measurements. A fixed count is predictable: the student knows what a part costs before starting. Later, the app can measure the student's own pace and say "your last part took about 9 minutes", which needs no guessing.
- **Leftover ideas** (fewer than 5 for a last part) are not merged into the previous part. They stay "not tested" and seed the next quiz, so every part is the same size.
- **Hitting the target.** About 12% of ideas fail question creation, so 5 ideas would often give 4. When every draft for an idea fails, the next unused idea replaces it until the part is full or the ideas run out. A replaced idea is "not tested", never "failed".
- **Building.** Part 1 is built first; later parts are built in the background while the student works. Each part shows as "ready" or "preparing". Creating 10 questions took about 5 minutes in testing.
- Questions are spread across the notes (`spread_order`), so any part covers different areas.

## Pausing and saving

The student can pause at any question and resume later. Saved per quiz: the current part and question, attempts used on the current question, and hints already shown. Finishing a part is the natural stopping point and gives that part's summary.

## What the student sees after a part

Four groups, for the topics in that part:

- **Passed.** Correct within 3 attempts. Shows how many attempts it took.
- **May need a little more review.** Correct, but only on attempt 3 (a "shaky" pass). It also appears on the review list with that notice.
- **Failed.** Still wrong after 3 attempts. Shows the idea label and its source sentence from the student's own notes.
- **Not tested.** Ideas in the notes not asked yet: later parts, leftover ideas, or ideas where no question passed the checks. The student is never marked wrong for these.

**"Failed" means only that the student got the answer wrong after three attempts.** A question the system could not make is "not tested".

**Review list order:** failed first, then shaky passes, then not tested.

## Decisions made while building 2c

- **On-screen summaries never show a not-tested topic's source sentence**, even when the quiz is done, because those topics seed the next quiz and the sentence contains the answer. Only the text export (2d) shows them. `summarize(final=True)` exists for that export.
- **One part is built ahead, never more.** While the student answers part 1, part 2 is made in the background; part 3 starts when they reach part 2. This keeps the local model free for grading.
- **Review lists only quizzes with at least one answered question.** A quiz not yet started has no review topics.
- **Answering counts as work.** Each answer keeps Nagbot quiet for 5 minutes and credits the time to the task. Pausing, or walking away for 5 minutes, brings the normal check-ins back on a fresh 20-minute ladder.
- **Where notes come from for now:** pasted into the Practice panel (the file reader is roadmap item 5).
- **Expiry** is 7 days after the quiz's last activity (still to be confirmed, see 2d).

## The Quizzes section

Lists every open quiz with: the task it came from, status (not started, in progress, Part 2 of 5, done), and when it expires. Opening a quiz resumes it.

## The Review section

Lists topics to review (failed, shaky and, lower down, not tested), each with its source sentence, plus a button to reattempt.

- **Not-tested topics seed the next quiz.** The student can keep going until every topic has been covered. Ideas whose question creation failed get another try, since the model varies between runs. Each idea is retried only a couple of times; after that it is listed as "couldn't be turned into a question" and stops coming back (never counted as failed).
- *Proposed:* **reattempt generates fresh questions** from the same source sentences, so the student isn't just remembering last time's answers. It costs model time, so it is built in the background like later parts. Passed topics are left out unless the student asks to redo everything.

## Expiry and the text document

- Quizzes and reviews expire. The current rule is 7 days after they end (DESIGN section 4). *Open:* 7 days may be short for a self-paced, multi-part quiz; 14 days is the alternative.
- **Text self-quiz document.** Available when a quiz is completed, and automatically if a quiz is about to expire unfinished. It holds the questions first and the reference answers in a separate section at the end, so the student can quiz themselves before looking. For an unfinished quiz it also lists the not-tested topics with their source sentences.
- The answer-secrecy rule (answers never reach the page before an attempt) is unchanged. The document is a deliberate export by the student.
- The document must be created **before** anything is deleted. If Nagbot is not running when a quiz expires, it creates the document on the next start and only then deletes the quiz.

## Data needed

One record per planned idea, kept with the quiz:

| field | meaning |
|---|---|
| `label` | the 3 to 6 word idea label from the plan |
| `evidence` | the verified source sentence |
| `status` | `asked`, `not_asked` (not in a built part yet), or `no_question` (every draft rejected, with a retry count) |
| `attempts` | 0 to 3 |
| `outcome` | `correct`, `wrong_after_3` or none |

Plus the quiz itself: its source task, its parts, the saved position, and an expiry time. Stored as JSON on disk (DESIGN D11). Today `make_questions` returns only passing questions plus counts, so it must also return the full idea list with each idea's status.

## Rules

1. `not_asked` and `no_question` ideas are shown as "not tested".
2. An idea is passed if any of up to 3 attempts is correct (`judge_attempt` kind `correct`). A pass on attempt 3 is shaky.
3. Hints between attempts do not change the outcome.
4. The summary never shows a reference answer for an unfinished question. After a question is finished or its 3 attempts are used, the source sentence is shown.
5. Labels come from a small model and may be vague ("cell structure"), so the source sentence is always shown beside the label.
6. Nagbot does not nag during a quiz. When the student pauses, nagging resumes.

## Prerequisite and risks

- **Grading must be trusted first.** "Failed" rests on `judge_attempt` marking wrong answers wrong. An automatic check (2026-12-23, `docs/experiments/grader-check.md`) found right answers marked correct 98% of the time and honest wrong answers never marked correct, but a bare list of the evidence's words marked correct in 13 of 24 cases (DEV-023). That is fixed (rerun: 0 of 96 wrong or cheating answers marked correct). Still do the human graded run (`--grade --test-grader`) for half-right and own-wording answers before building this.
- **Question quality is unjudged.** The 88% final-test rate counts checks passed, not human review. Read a sample from `docs/experiments/final-test-questions.md`.
- **Creation time.** Background building must not slow the student; a part that is not ready shows "preparing".

## Not changed by this note

Question creation, the checks and the planner. This note adds recording and reporting of what the student does, plus the dashboard sections around it.
