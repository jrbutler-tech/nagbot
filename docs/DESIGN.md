# Design

How Nagbot is put together, and why. This document covers the architecture, the decisions that shaped it (with the alternatives that were rejected), the privacy model, how it is tested, and what is known to be weak. For what is built and what is next, see [ROADMAP.md](ROADMAP.md).

## 1. The problem

Studying alone makes it easy to drift. Timers rely on you pressing a button and being honest. Nagbot looks for **evidence of work** instead: the files behind your tasks changing. When that evidence stops, it nags. When you finish something, it can quiz you on it, in a way that never hands you the answer.

What it deliberately is not:

- **Not a time tracker for its own sake.** Hours matter only because they help you stay on track.
- **Not a full task manager.** At most 10 tasks can be open, and 5 of them can watch a file. Long-term plans belong on a calendar.
- **Not surveillance.** It reads the modified time of the few files you chose, and nothing else.
- **Not an answer machine, and not coercive.** It names what to revisit, never the solution, and every suggestion can be declined.

## 2. Architecture

```
  menu bar (rumps)            dashboard page + local server          reply box
  nagbot/menu.py              nagbot/dashboard.html <-> nagbot/dashboard.py        nagbot/brain.py
        \                            |                                  /
         +-----------------> nagbot/app.py <---------------------------+
                         (owns all state, one lock)
                         /                          \
                 nagbot/core.py                       nagbot/sessions.py
        (state machine: timers,             (ledger: tasks, sessions,
         file watching, nagging)             weekly plan, saved as JSON)

   used by the app:  nagbot/file_finder.py (find a file by name)
   quiz (separate):  quiz/engine.py + quiz/checks.py + quiz/llm.py  <-  tools/quiz_lab.py (terminal)
```

### Code map

| File | Role |
|---|---|
| `nagbot/menu.py` | Menu bar front end (`rumps`). Shows state and forwards clicks. No logic |
| `nagbot/app.py` | The coordinator. Owns the one `Nagbot`, one `Ledger` and one `QuizManager`. Every action is thread-safe and returns a message for the user. Quiz calls do not hold its lock while the model works |
| `nagbot/core.py` | The state machine: modes, session timer, check ladder, watching files, following the focus, quiet while a quiz is answered |
| `nagbot/sessions.py` | The ledger: tasks, sessions, weekly plan, credited hours, History and its purge |
| `nagbot/file_finder.py` | Finds a file by name across iCloud Drive, Google Drive, and OneDrive |
| `nagbot/brain.py` | Reply box: turns a typed sentence into one validated action using the local model |
| `nagbot/dashboard.py`, `nagbot/dashboard.html` | A local web server with a small JSON API (including the quiz routes), and the page it serves |
| `quiz/checks.py` | Rule-based quiz checks: no model, no network |
| `quiz/engine.py` | Planner, Question Creator, fact-checking Evaluator, grader, Prober, and the review items |
| `quiz/llm.py` | The one place that calls the local model and returns JSON |
| `quiz/session.py`, `quiz/summary.py`, `quiz/manager.py` | The pausable quiz (parts of 5), its summary and review list, and the manager the dashboard talks to. See [quiz-summary-design.md](quiz-summary-design.md) |
| `tools/quiz_lab.py`, `tools/plan_lab.py`, `tools/final_test.py`, `tools/grader_check.py` | Terminal tools to try and measure the quiz with the real model. Results are saved in `docs/experiments/` |
| `devlog.py`, `.gitmessage` | Helper for the private development log, and the commit message template |
| `tests/`, `Sample_files/` | The tests, and sample notes for trying the quiz (with `expected_ideas.json`, the ideas each file should yield) |

New features get their own file and are wired in through `nagbot/app.py`.

### How a session flows

1. **Work now** makes the app record a session in the ledger and start the timer in the state machine.
2. Every 15 seconds a heartbeat checks whether the session or a break has ended. When the current check interval has passed, it compares each watched file's modified time with a marker. The first check comes 15 minutes after the session starts, to give time to get going.
3. **A change** is reported through a callback. The app credits the elapsed minutes (capped at one interval, so a sleeping laptop can't inflate the total) to the task whose file changed, and the interval resets.
4. **Silence** steps the interval down (20, 15, 10 minutes), then switches to nagging every 8 minutes until any watched file changes.
5. **When time runs out** the session closes and Nagbot asks whether to keep going.

The mode table:

| Mode | Meaning | Check interval | Moves to |
|---|---|---|---|
| Off | No session running | none | Working, on Work now |
| Working | Waiting for a change in any watched file | 20 min, stepping down | Stays Working on change. After silence: Nagging |
| Break | On a break | none | Nagging when the break ends |
| Nagging | Waiting for any change after the marker | 8 min | Working on any change |

Other behavior worth knowing:

- A break extends the session by the time actually used, and coming back early gives the unused minutes back.
- Asking for a break while no session is running is declined with a message, instead of silently doing nothing.
- If no task has a file, Nagbot falls back to watching the single `TARGET` file set in `nagbot/core.py`. The menu's *Switch file...* changes only that fallback.
- Open tasks keep Nagbot awake even after the weekly hours target is met (`OPEN_TASKS_KEEP_AWAKE` in `nagbot/sessions.py`).

### File search

`nagbot/file_finder.py` looks in each cloud folder on its own: first Spotlight (`mdfind -onlyin <that cloud's folder>`), then, if that finds nothing, a walk of the folder with a depth and time limit. Searching `~/Library/CloudStorage` as a whole was unreliable in testing, while each cloud's own folder (for Google Drive, `My Drive`) worked.

What you type is split into words. A file matches if its name contains every word, in any order, ignoring case, with underscores and hyphens counted as spaces. Spotlight is asked for the longest word, and its loose results are then filtered by all the words. Hidden folders are skipped. Paths are kept exactly as found, because real folders can end with a space and real files can start with one. Up to five matches are shown, newest first, and Nagbot never picks for you, since the same name often exists in several places.

### Threads and state

The menu timer and the dashboard's web server run on different threads. Every public action on `NagbotApp` takes one re-entrant lock (re-entrant because the heartbeat can start a new session from inside its own tick). The state machine has its own lock. Callbacks that call back into the app run **after** the state machine's lock is released, which avoids a deadlock.

### Storage

One JSON file, `~/.nagbot/data.json`, written to a temporary file and then renamed so a crash can't leave half a file. Totals (hours today, this week, remaining) are **computed** from the stored sessions and tasks, never stored, so they can't drift out of sync. The one exception is deliberate: a finished task's estimated hours are folded into a per-week total before the task is purged, so deleting details never changes a week's hours.

### How progress and time are counted

| Source | Measured by | Certainty |
|---|---|---|
| Observed | Time blocks where a watched file changed | Firm |
| Estimated | A finished task, credited a range (for example, reading: 2 to 3 hours) | Low and high |

A finished task is credited with the **larger** of its observed and estimated time, never both, so nothing is counted twice. A weekly hours goal and a task list work together: the task list is the real target when something is due, and hours are the target when you only know how much time to give. If a reported time and a prediction are extremely far apart (a hard problem can take 5 hours instead of 1 to 2), the estimate is dropped and only observed time counts.

## 3. Key decisions

Each entry: what was decided, why, what else was considered, and what it costs.

### D1. Sessions, not fixed work hours

- **Decision.** Nagbot is off until you start a session. Off means "no session is running."
- **Why.** The first version gated everything on a fixed 3 to 6 PM window. Anything started outside it flipped straight back to Off, and it punished starting early. Real study doesn't keep a schedule.
- **Considered.** A fixed window with a manual override; reading the schedule from a calendar.
- **Cost.** You have to start sessions yourself. A single, polite "start a session?" prompt is planned to cover that without nagging.

### D2. Evidence of work is a file's modified time

- **Decision.** Each task can watch one file. Nagbot compares modified times with a marker, and the focus follows whichever task's file changed.
- **Why.** It is cheap, private (one timestamp, nothing else), and works with any app that saves files.
- **Considered.** Keystroke or screen monitoring (invasive); per-app integrations (not available for the apps in question); self-report only (the thing this project is trying to avoid).
- **Cost.** It is only as timely as the file's saves. Cloud sync adds lag, and some apps save in batches. GoodNotes' automatic backup, for example, waits about 12 hours between runs by default, according to its help pages, though the frequency can be raised. Google Docs appear locally as small pointer files, and one test showed their modified time moves when a doc is edited. Online-only cloud files are placeholders. These limits are listed in section 7, and the quiz is built so it never depends on file timing.
- **Detail that matters.** A change counts only if it is **strictly after** the marker. With "at or after," the change that set the marker would count as new work on every later check, and nagging would never start.

### D3. One coordinator, thin interfaces

- **Decision.** `NagbotApp` owns all state. The menu, the dashboard, and the reply box hold no logic: each calls a method and shows the message it returns.
- **Why.** An early problem was the interface and the state machine disagreeing. With one owner and one lock, they can't.
- **Cost.** The coordinator grows. The rule that new features get their own file and are wired in through it keeps that manageable.

### D4. The model proposes, code decides

- **Decision.** The local model never has the last word. In the reply box it can only pick from a fixed list of actions, and its output is validated and clamped. In the quiz, every draft passes rules before a person sees it.
- **Why.** A small local model is helpful but inconsistent. Rules don't get tired or talked around.
- **Considered.** Trusting the model's output; letting it call tools directly.
- **Cost.** Some good drafts are rejected, which costs time, not correctness.
- **A lesson from this.** When the model picked the wrong action twice, the cause was that the right action didn't exist in its list. Check that first.

### D5. Quiz questions are grounded in the student's own text

A question is written from the student's notes and must survive these checks, in order:

1. The model first picks a supporting sentence, then writes the question and answer from it (the order of the fields it fills in is deliberate).
2. **Evidence check (rules).** The quoted evidence must really appear in the notes, ignoring punctuation. Invented evidence is rejected.
3. **Support check (rules).** The answer's key terms must appear in the evidence.
4. **Leak checks (rules).** Neither the question nor the hint may contain the answer or most of its key words, alone or together.
5. **Leak check (model).** Two narrow calls, one on the question and one on the hint, each asking only whether that text states the answer. A broader "is this strict enough" prompt made a 4B model reject about 88% of good drafts (DEV-012). An unusable reply still counts as a leak.

   A reworded evidence quote is repaired to the closest sentence in the notes before the quote check, rather than rejected.
6. **Blind answer (model).** The model answers the question from the notes without seeing the reference answer. If it can't, or disagrees, the draft is thrown away.

### D5a. Plan the ideas first, then ask once per idea (DEV-013)

Letting the model pick what to ask about, one draft at a time, gave near-duplicate questions and made it quote sentences badly. So the work is split into three separate roles:

1. **Planner (model, then code).** One call per piece of the notes lists the distinct ideas, each with a 3 to 6 word label and an exact sentence from the notes. Code then verifies every quote (repairing reworded ones), drops instructions and to-do lines (they are real quotes, so the quote check alone would pass them), and merges two topics that cite nearly the same sentence or share their label words. Duplicates are judged by code, not the model, because a small model is unreliable at "is this similar?".
2. **Creator (model).** Writes one question for one idea, from that idea's own sentence. The topic's checked sentence replaces whatever evidence the model typed.
3. **Evaluator (a separate model call, different job).** A fact checker that sees only the question, answer and evidence, never the notes or the writer's reasoning, and answers one yes/no: does this evidence state this answer? This is aimed at hallucinated answers that are plausible but not in the notes. It sits on top of the code checks and the blind answer, and it is a different line of thinking from the writer's.

**Planning big notes.** Each idea records where its quote sits in the notes. Notes are read in blocks of at most about 2,500 characters (one block for short notes), each told which ideas are already listed, because the model lists only about 16 to 25 ideas per call. A cut-off reply keeps its finished ideas and resumes after the last sentence used. A repair step looks again at untouched stretches, and runs automatically when the notes are longer than 5,000 characters. Repeated tests (3 runs each) show it finds 3 to 4 more of the expected ideas on notes over about 6,000 characters for 10 to 25% more time, and nothing on notes under about 4,000 characters. Results are in [experiments/plan-strategy.md](experiments/plan-strategy.md); the first single-run report is plan-strategy-run1.md.

**The evaluator is visible.** The fact checker writes a one-sentence reason before its verdict, and `tools/quiz_lab.py --reveal` shows every draft's verdict, reason and text.

**Honest count.** The quiz makes at most one question per idea, so it can return fewer than asked. If the notes teach three ideas, it makes up to three questions and says so. A question is never forced, and an idea is never reused to reach a number. After the questions are made, a code-only review drops a question whose answer is nearly the same as an earlier one.

**Single idea per question, for now.** Questions that tie several ideas together (harder, more abstract, with a scenario) are deferred: they need several quotes in the model's context and a looser answer-support check. Difficulty is a tendency, not a box: any level may touch more than one idea, but nothing is built to require it yet.

**Measured on long notes (DEV-021).** 11 long files, 2 runs each: 88% of ideas tried gave a question that passed every check. Pass rate varies by up to 29 points between runs of the same file, and noisy or history-style notes score lowest (77 to 83%). Two thirds of rejected drafts fail the answer-support rule (DEV-019). Details in [experiments/final-test.md](experiments/final-test.md).

**Known limits.** One bad plan affects the whole quiz. The planner can still pad, over-merge two facts in one sentence, or give broad labels. Notes with only a few ideas give few questions, by design.

Up to four drafts are tried. If none pass, no question is shown, and the app asks for more or different material.

Safeguards around it:

- **The reference answer and evidence never leave the engine.** A question's public view contains only the question text, source, kind, and difficulty.
- **Everything shown is checked or fixed.** Students see fixed wording, hints that passed the leak checks (with a fixed sentence as the fallback), and concept names that don't contain the answer. The model's own words are never shown directly.
- **Notes and typed answers are data, not instructions.** They are wrapped in tags the model is told to treat as data, and the closing tag can't be forged from inside them. Output is forced into a fixed JSON shape.
- **The model grades, code only refuses.** Whether an answer means the same as the reference is judged by the model alone: shared words do not make an answer right ("it is not the mitochondria"), and a synonym can be right with no shared words. Code only handles the clear-cut wrong cases first: a blank answer, and a bare list of keywords (three or more one- or two-word items, unless the reference is itself a list), both incorrect without asking the model (DEV-023, DEV-024).

Considered: trusting the model's self-check; multiple choice (hides the leak problem rather than solving it); verifying against the web for questions written from the student's own notes (the notes are the source of truth).

Cost: about four model calls per question, and strict checks lower the share of drafts that survive. That share is measured, not assumed (see section 6).

**Failure handling.** One unreadable reply costs one draft, not the run. An unreachable model stops everything with a message that says so. A grade the model can't produce is reported as "unclear," never guessed as wrong.

### D6. Privacy by default

- **Decision.** Only Study tasks are ever searched online, and only after a short delay in which the task can still be removed. Personal, Work, and Reminder tasks stay on the computer. A quiz on a non-Study task asks whether to use your own material only (the default) or search too. The topic picker resets to Personal after every added task, so searching is always chosen on purpose.
- **Why.** Task names can be personal. Opt-in is safer than opt-out.
- **Also.** The model is local. History and review items are deleted 7 days after they end. The local dashboard accepts connections only from this machine and requires a header that other websites can't add, so a page open in your browser can't control your sessions.
- **Cost.** One more click for Study tasks that you want searched, and a choice to make for others.
- **Status.** Built: topics, the reset to Personal, the 7-day History purge, the local model, and the locked-down dashboard. Planned: the delayed search itself and the own-material-or-search prompt (see the roadmap).

### D7. A local model, not a hosted one

- **Decision.** All language work uses a model running through Ollama on the same Mac.
- **Why.** Notes are personal, it costs nothing, and it works offline.
- **Cost.** A small model is weaker and slower (tens of seconds per question). The checks in D5 exist because of this, and the evaluation in [QUIZ_EVALUATION.md](QUIZ_EVALUATION.md) measures whether it is good enough before the quiz goes anywhere near the dashboard.

### D8. A local web page, not a native widget

- **Decision.** The dashboard is a small web page served by Nagbot, opened in a browser or its own window.
- **Why.** A native Mac widget is built in Swift with Xcode, and widgets only support simple buttons and toggles. Adding a task needs typing.
- **Cost.** It isn't a system widget. One may be added later as a glanceable extra, with the dashboard still handling anything that needs typing.

### D9. Hard limits on tasks

- **Decision.** 10 open tasks, 5 of them watching a file, and reminders at most 7 days ahead.
- **Why.** Attention is finite, and watching a handful of files is simple. Longer plans belong on a calendar, and a long-dated item would crowd out the immediate ones this tool is for.

### D10. The search backend is deferred and kept swappable

- **Decision.** Web search sits behind one small function. The language model never searches on its own: code runs the search, then the model reads the results.
- **Considered.** SearXNG in its own environment (roughly 100 to 140 MB of memory), SearXNG in Docker (a full virtual machine on a Mac, so far heavier), the `ddgs` package (one install, no server, but unofficial and rate-limited), and Ollama's hosted search (needs an account).
- **Plan.** Try the lightest first and measure how often searches fail before committing.

### D11. JSON on disk, not a database

- **Decision.** One JSON file with atomic writes.
- **Why.** The data is small, single-user, and easy to read and back up.
- **Cost.** No concurrency across processes. The in-process lock covers the real cases here.

## 4. Privacy model

| Data | Where it goes today | Planned |
|---|---|---|
| Task names and files | Stays on this Mac (`~/.nagbot`) | Only Study task text may be sent to a search engine |
| Notes used for a quiz | Read locally, sent only to the local model | Unchanged |
| Questions and answers | In memory, deleted when the task ends | Unchanged |
| History and review items | Deleted 7 days after they end | Unchanged |
| Weekly hours | Kept as plain numbers | Unchanged |
| Search queries | Nothing is searched online yet | Study tasks only, opt-in for the rest |

## 5. Interfaces and security of the dashboard

The server listens on `127.0.0.1` only. It checks the `Host` header, which blocks a technique where a hostile site points its own address at your machine. Every change request must carry an `X-Nagbot` header, and a web page on another site can't add that header without a cross-site permission check, which the server never grants. Task text is inserted into the page as plain text, never as HTML.

## 6. Testing

- **Unit tests.** They cover the quiz rules (including leaks across question and hint, invented evidence, long answers, repeats, and PDF-style text cleaning), the planner (block splitting, quote ranges, cut-off recovery, repair, conservative merging, spread across the notes), the pipeline using a **scripted fake model that supplies bad drafts on purpose**, model failures such as cut-off replies, the lab's report logic, file search, and the log helper. They need no Ollama and no network. Run them with `python -m unittest -v`.
- **Planning experiments.** `tools/plan_lab.py --compare --repeat 3` runs every planning strategy on the sample files and saves the results in `docs/experiments/`. Because the model's plans vary between runs, conclusions need repeated runs: a single run once suggested repair was not worth its cost, and three runs showed it helps on notes over about 6,000 characters.
- **Measured quality.** `tools/quiz_lab.py --grade` produces a pass or fail report against numeric targets: zero leaks, zero wrong answers marked correct, and at least 90% correct hidden answers, among others. Leaks can't be fully ruled out by rules, so a person judges them, and zero in 20 questions only shows the true rate is probably below about 15%.
- **Not in the suite.** The dashboard was checked with a headless browser during development, but those checks aren't automated yet. The menu bar app, real Spotlight search, and the real model are only exercised on a Mac with Ollama running.
- **Bug workflow.** Fix a bug with a test that fails before the fix and passes after, when possible.

## 7. Known limitations

- **File timing.** Detection depends on when a file's modified time moves. Cloud lag, batched backups, pointer files, and online-only placeholders can all delay or hide work. Raising GoodNotes' backup frequency helps.
- **A small model may not be good enough.** Generation now passes about 75 to 100% of attempted ideas on the sample files, but the graded run (leaks, correct answers, grader) has not been repeated since the redesign. That is the current milestone.
- **The planner lists only about 16 to 25 ideas per call,** whatever the context window, so notes are read in blocks of at most 2,500 characters. Even the best strategy left roughly a quarter of the substantive sentences untouched, and nobody has judged how many of those were real ideas.
- **Plans vary from run to run** with the same input, and the idea lists used to score them are the author's own.
- **Glossary and formula notes are weak spots.** A definition is quoted without its term ("the basic economic problem..." not "Scarcity: ..."), so the answer is not in the evidence. Evidence under 25 characters, such as `v = u + at`, is dropped, and the key-word checks ignore symbols and one-letter names, so they are blind on formulas. See DEV-017 and DEV-018.
- **Abstract answers fail the answer-support check** (60% of the answer's key words must be in the evidence). Deferred (DEV-019).
- **The interactive quiz in the lab** still writes one question at a time on the older path, without the plan.
- **Plain-text notes only** for the quiz. Handwriting (GoodNotes) and Google Docs aren't readable as text by a model yet.
- **Notification icon.** Banners come from `osascript`, which can't set an icon, so they show Script Editor's. A custom icon needs a packaged app.
- **macOS only.** It relies on the menu bar toolkit and Spotlight.
- **A person must judge the leak rate.** The rules catch literal and near-literal leaks and a model checks the rest, but neither is proof.

## 8. What building it taught

- When a model picks the wrong option, check that the right option exists.
- "Changed since X" must exclude X.
- A model call needs room for its whole answer, and one bad reply should cost one step, not the whole job.
- A default that carries over between uses (like a chosen topic) is a privacy decision.
- Be explicit about what you couldn't test, and test the rest hard.
