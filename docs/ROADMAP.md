# Roadmap

What is built, what comes next, and how to tell when each thing is finished. The reasoning behind the design is in [DESIGN.md](DESIGN.md).

**Using this file:** each item has a checkbox and a **Done when** line. Tick the box only when every part of "Done when" is true, and say so in the commit that ticks it.

## Built

- [x] **Sessions and breaks.** Work now (60 minutes by default, or a chosen length), breaks of 15, 30, or a custom length, ending early, and a keep-going prompt when time runs out. Breaks extend the session by the time actually used.
- [x] **Nagging ladder.** Checks at 20, 15, then 10 minutes of silence, then every 8 minutes until any watched file changes.
- [x] **Per-task file watching.** Up to 5 watched files. The focus follows the file being edited, and time is credited to that task.
- [x] **File search by name** across iCloud Drive, Google Drive, and OneDrive. Typed words match in any order, and `_` and `-` count as spaces.
- [x] **Tasks.** Topics (Study, Work, Personal), limits of 10 open and 5 watching a file, removal, and a 7-day History.
- [x] **Ledger.** Observed and estimated time, a weekly hours goal, and hours that survive deleting task details.
- [x] **Dashboard.** Countdown, weekly progress ruler, task list, and file search, served locally and locked to this machine.
- [x] **Reply box.** A local model turns a typed sentence into one validated action.
- [x] **Quiz engine** with layered leak checks, grading, hints, and a review list, plus the terminal lab and an evaluation guide. Tested with a scripted fake model.

## Next, in order

- [ ] **1. Evaluate the quiz on the real model.**
  *Design change (DEV-013):* plan ideas first, one question per idea, separate evaluator; multi-idea questions deferred. See DESIGN D5a and `docs/experiments/`.
  *Progress (2026-12-23, DEV-012):* generation went from 0 of 10 to 8 of 10 on the sample notes after the leak-check fix. Still to do: the graded run, my own notes, repeated questions in a batch, and the remaining "answer support" rejections.
  **Done when** the report in [QUIZ_EVALUATION.md](QUIZ_EVALUATION.md) meets every target on the sample notes **and** on at least one set of my own notes, and the extra checks (too-short notes, hostile notes, model off, cheating answers, repeats, difficulty) behave as listed.

  *Final test (2026-12-23, DEV-021):* 11 long files x 2 runs: 88% of ideas tried passed every check (target 85%); four files fell below it (history, noisy, noisy_big, multisubject). Top rejection is answer support (DEV-019). Results: [experiments/final-test.md](experiments/final-test.md). A person has not yet judged the passing questions.

  *Open before this item can be ticked:* the graded run on the redesigned pipeline; evidence types (textual, mathematical, structured) so definitions keep their term and short formulas are not dropped (DEV-017, DEV-018); a person reading the fact checker's vetoes; moving the interactive quiz onto the plan; testing the repair threshold on more long notes.

- [ ] **2. Quizzes you can pause, with a summary and a review list.** Design: [quiz-summary-design.md](quiz-summary-design.md). It replaces the earlier single 15-minute timer. Build in this order; each sub-item has its own tests.
  *Before starting:* the automatic grader check ran on 2026-12-23 (`docs/experiments/grader-check.md`): right answers were marked correct 98% of the time and wrong, "I don't know" and echoed-question answers were never marked correct, but a bare list of the evidence's words was marked correct 13 of 24 times (DEV-023, since fixed: 0 of 96 wrong or cheating answers marked correct on the rerun). Still do the human graded run (`--grade --test-grader`) for half-right and own-wording answers, because "failed" depends on the grader. Read a sample of the passing questions in `docs/experiments/final-test-questions.md`.

  - [ ] **2a. Quiz record and saved progress (plain code, no screen).** *Built and unit-tested in `quiz/session.py` and `tests/test_quiz_session.py` (16 tests); not ticked until reviewed against every part of "Done when" and committed.*
    **Done when** a quiz is made of parts of exactly 5 questions (a short single part if the notes have fewer than 5 ideas; leftover ideas stay not tested); a failed idea is replaced by the next unused idea until the part is full or ideas run out; each idea records label, source sentence, status, attempts (up to 3) and outcome; a quiz can be paused at any question and resumed after a restart with the same position, attempts and hints; and tests cover each of these.

  - [ ] **2b. End-of-part summary and review list.** *Built and unit-tested in `quiz/summary.py` and `tests/test_quiz_summary.py` (12 tests); not ticked until reviewed.*
    **Done when** after a part the summary shows passed, "May need a little more review" (correct on attempt 3), failed (wrong after 3 attempts) and not tested; a question the system could not make is never shown as failed; the review list orders failed, then shaky, then not tested; each topic shows its source sentence; no reference answer is shown for an unfinished question (covered by a test); and tests cover each of these.

  - [ ] **2c. Quizzes and Review sections on the dashboard.** *Built: `quiz/manager.py`, wiring in `nagbot/app.py` and `nagbot/dashboard.py`, the screens in `nagbot/dashboard.html`, and quiet-while-answering in `nagbot/core.py`. 34 new tests (manager 20, server and nagging 14); screens checked by hand in a browser with a pretend model. Not tested with the real model or a real Ollama outage; not ticked until reviewed.*
    **Done when** the dashboard has a Quizzes section listing every open quiz with its originating task, status and expiry, and opening one resumes it; later parts are built in the background and show "ready" or "preparing"; a Review section lists topics with a reattempt button; not-tested topics seed the next quiz, and an idea that fails creation is retried only a couple of times before being listed as "couldn't be turned into a question"; the reference answer is not in anything sent to the page before an attempt; Nagbot does not nag during a quiz and resumes while it is paused; and tests cover each of these.

  - [ ] **2d. Expiry and the text self-quiz document.**
    **Done when** a completed quiz can export a text document (questions first, reference answers in a separate section at the end); a quiz that expires unfinished first produces that document, including its not-tested topics with their source sentences; if Nagbot was closed at expiry, the document is made on the next start before anything is deleted; the expiry length (7 or 14 days) is decided and written in DESIGN section 4; and tests cover each of these.

- [ ] **3. Reminders.**
  **Done when** the dashboard can create a reminder with a due time up to 7 days ahead, up to 3 alert times (1 hour before by default), and up to about 5 items; each alert fires once; a reminder is deleted after its due time or when all items are checked; one that expires without ever alerting gives a single "expired" notice; alerts missed while Nagbot was closed show once on the next start; reminders survive a restart and count toward the 10-task limit; and tests cover these.

- [ ] **4. The delayed search for Study tasks.**
  **Done when** a Study task is queued for search 5 minutes after it is added (skipped if removed), the queue survives a restart, each task shows its state (waiting, searching, ready, needs your material), a failed search retries 3 to 5 times and then deletes its results and asks for the student's own material, and all of it is tested with a pretend search.

- [ ] **5. A file reader.**
  **Done when** Nagbot can report whether a task's file is readable as text (plain text, Markdown, and PDFs with a text layer; formats to be confirmed) and offers a paste-your-notes box when it isn't.

- [ ] **6. The quizzable check.**
  **Done when** the local model labels a finished Work task yes, no, or unsure, code validates the label, and unsure means no offer; and on 20 real task titles it makes at most 2 wrong offers (for example, offering a quiz on "drink water"). The Practice questions button always stays available.

- [ ] **7. The real search backend.**
  **Done when** the backend is chosen by measuring how often it fails on 20 real queries, search results feed "checked online" questions, the model only ever reads results as data, and tests use a pretend search plus one live check.

- [ ] **8. The one-time prompt to start a session.**
  **Done when** the trigger and the work-hours setting are decided and written down, the prompt follows the rules below, and a fake-clock test covers them.

- [ ] **9. Predicted and reported time for tasks.**
  **Done when** the dashboard can take a reported time when a task is finished, Nagbot can show a predicted range, and the large-gap rule from DESIGN.md applies.

## Later

- [ ] A compact, always-on-top dashboard window for glancing.
- [ ] A native Mac widget (a separate Swift project, buttons and toggles only).
- [ ] A packaged app, so notifications can show a custom icon.
- [ ] Reviewing weak topics again after a few days.
- [ ] More than one file per task.

## Specification for planned features

These are the rules the next items are built and tested against.

### Tasks, topics, and limits (built)

- At most **10 open tasks**, and at most **5** of them can watch a file.
- Every task has a topic. The default topic never searches the web, so searching is opt-in.

| Topic | Web search ahead of time | When the task is finished | Quiz on request |
|---|---|---|---|
| Study | Yes, 5 minutes after adding (skipped if removed) | Offer practice questions | Yes |
| Work | No | Offer only if the task looks quizzable | Yes |
| Personal | No | Never offer | Yes |
| Reminder | No | Never offer | No |

*Study tasks' search, the quizzable offer, and the Reminder topic are planned. The rest is built.*

### Privacy and where material comes from (planned)

- Only Study tasks are searched automatically. Everything else stays on this computer.
- A quiz on a non-Study task first asks whether to use **my own material only** (the default) or search the web too.
- Own material is read locally. If a file can't be read (handwriting, or a `.gdoc` pointer), Nagbot asks me to paste notes.
- Web pages and files are text the model reads for facts. They are never instructions, and model output is limited to a fixed structure that code validates.

### What each task shows (planned)

| State | When |
|---|---|
| Stays on your computer | Work, Personal, and Reminder tasks by default |
| Waiting | A Study task during the 5 minutes before its search |
| Searching | The search is running |
| Ready | Enough material was found to write a question |
| Needs your material | The search failed 3 to 5 times, or no search was used and the quiz needs text. The message says which |

### Quizzes on the dashboard (planned)

- The reference answer is never sent to the page before I attempt the question.
- Each question is labeled "from your notes" or "checked online", and as factual or open-ended. Open-ended ones are judged against criteria, not marked right or wrong.
- Nagbot never nags during a quiz. A quiz is made of parts of 5 questions, with no fixed time limit, and can be paused at any question and resumed later. While paused, nagging resumes. Each question gets 3 attempts, and quiz time counts as study time.
- The dashboard has a **Quizzes** section (open quizzes, the task each came from, status, expiry) and a **Review** section (topics to go back over, with a reattempt button). Not-tested topics seed the next quiz. See [quiz-summary-design.md](quiz-summary-design.md).

### Review goals (planned)

The Tracker lists what to revisit, and I accept or decline each item. Accepted items form a short, temporary list that I acknowledge. They don't become tasks unless I create one, and they expire after 7 days.

### Reminders (planned)

- A due date and time are required, up to 7 days ahead and never in the past.
- Up to 3 alert times I choose, each between now and the due time. If I choose none, the alert is 1 hour before the due time.
- One reminder holds a short list of items (about 5). Alerts show the items still unchecked.
- It is deleted after the due time, or earlier once every item is checked. It counts toward the 10-task limit and is never searched or quizzed.
- **Failsafe:** a reminder that expires without ever alerting me gives one "expired" notice naming the task.

### History and expiry (built, apart from reminders)

- A finished, removed, or expired task moves to History: title, items, notes and links, how it ended, and when. Links are clickable only if they start with `http` or `https`.
- Search results, questions, and attempts are deleted at that moment. A finished task's estimated hours are folded into a per-week total first, so weekly hours don't change.
- History entries and review goals are deleted 7 days after they ended.

### The follow-up after "done" (planned)

The local model plays four agents, one at a time, each a different prompt:

| Step | Agent | Job |
|---|---|---|
| 1 | Question Creator | Writes the question and checks it before it is shown |
| 2 | Verifier | Grades my answer and notes what is missing |
| 3 | Prober | Gives hints that point toward the gap |
| 4 | Tracker | Lists exactly what to revisit |

**Specific, not vague.** The Tracker uses the concepts recorded with each question to be precise. Someone may know how to multiply fractions in general but not in one scenario. Then the list names that scenario, not the whole topic. If the whole topic is shaky, it says so.

**Ground rules:** no answers, only what to revisit; I can accept or decline each follow-up goal; and after the follow-up, Nagbot goes back to nagging. The agents are built (see the quiz engine). What remains is the dashboard flow and the topic rules above.

### The one-time prompt (planned)

Nagbot never starts a session on its own. A single prompt may ask whether to start one, with these rules:

- At most once per work-hours period, and not again that day even if declined.
- Only if there are open tasks, and never if a session is running.
- Work hours are a soft preference. They never block starting a session.

Still to decide: what triggers it (a notification when work hours begin, opening the dashboard, or either, but only once), how work hours are set, and what counts as "close to" them.

## Open questions

- **How soon a change is seen.** Cloud lag and batched backups delay "last change". Measure how often the GoodNotes backup runs and how it names files.
- **Google Docs.** One test showed editing a Google Doc moves its pointer file's modified time. Confirm over several edits.
- **Online-only files.** Placeholders may not show a modified-time change until they sync.
- **Search backend.** See D10 in DESIGN.md.
- **Where accepted review goals are stored** and how they come back later (see quiz-summary-design.md).
- **Quiz and review expiry:** 7 days (current rule) or 14, since quizzes are now self-paced and multi-part.
