# Nagbot

A small accountability bot that lives in your Mac menu bar. It helps you start working, notices when you stop making progress, and nags you back to it. A dashboard window holds your session controls, weekly progress, and task list. Each task can watch its own file, so Nagbot can tell what you are working on.

## Goal

**Keep me working on what I said I would, without me having to police myself.**

Nagbot should:

1. **Never force a session on me.** Nagbot is always running, but it only starts nagging after I start a session. Pressing **Work now** starts one. Planned: a single, polite prompt asking whether I want to start a study session (see [Planned: asking once](#planned-asking-once)).
2. **Detect real progress, not promises.** It watches the files behind my tasks and treats a change as evidence of work.
3. **Follow what I am doing.** If I work in a different task's file, Nagbot notices and follows me instead of nagging.
4. **Escalate gently, then persistently.** If every watched file goes quiet, it checks in on a shrinking ladder (20, 15, 10 minutes), then nags every 8 minutes until it sees progress.
5. **Respect honest breaks.** A break pauses the nagging and extends the session by the time actually used.
6. **Track what I actually did.** Every session is logged, and time is credited to the task whose file changed.
7. **Help me check that I understood.** When I finish a task, Nagbot can run a short follow-up (see [When I say "done"](#when-i-say-done)). It never gives answers, and I can decline anything it suggests.

Nagging is the main job. The follow-up is an optional way to grow, never something forced.

## Non-goals

- Not a time tracker for its own sake. Hours matter only because they help me stay on track.
- Not a full task manager. At most 10 tasks can be open at once, and only 5 of them can watch a file. Long-term plans belong on a calendar.
- Not a surveillance tool. It looks at the modified time of the few files I chose, nothing else.
- Not an answer machine. It points at what to revisit, never at the solution.
- Not a coercive tutor. Growth suggestions are offered, never forced.

## Sessions and goals

**A session** is one stretch of work. It starts with **Work now** (default 60 minutes, or I set a timer). When time is up, Nagbot asks whether I want to keep going (30 more minutes) or call it.

**Weekly goal.** I can set a weekly hours target, which is useful when I know how long I want to work but not exactly what is due. Tasks and hours work together:

| What I know | Goal Nagbot tracks | Done means |
|---|---|---|
| What is due | Tasks | Every open task is complete |
| Only how much time to give | Hours | Weekly hours reached |
| Both | Tasks first, hours as a floor | Tasks complete and hours roughly met |

By default, open tasks keep Nagbot awake even after the hours target is met (`OPEN_TASKS_KEEP_AWAKE` in `nagbot/sessions.py`).

**What counts as work.** Two kinds of credit, stored separately:

| Source | How it is measured | Certainty |
|---|---|---|
| **Observed** | Time blocks where Nagbot saw a watched file change | Firm |
| **Estimated** | A finished task, credited with a range (reading: 2 to 3 hours) | Low and high |

Each finished task is credited with the larger of its observed and estimated time, never both, so nothing is counted twice.

**Estimating a task.** Three numbers are kept per task: Nagbot's *predicted* range, my *reported* time, and the *observed* time. If my report and the prediction are extremely far apart (a hard problem can easily take 5 hours instead of 1 to 2), Nagbot stops arguing about the number, credits only observed time, and focuses on the task itself: a debrief and a review of what is left. *The input for predicted and reported time is not built yet.*

## Tasks and watched files

Each task has a name and, optionally, a file to watch. I never type a path.

- **Finding the file.** When adding a task I type part of the file's name. Nagbot searches my cloud folders (iCloud Drive, Google Drive, OneDrive) and shows up to five matches, newest first, each labeled with its cloud and folder. I pick one. Nagbot never picks for me, because the same name often exists in several places.
- **Limits.** At most 10 open tasks, and at most 5 of those can watch a file. This keeps the number of watched files small. Finishing or removing a task frees its slot.
- **Focus.** The focus is the task I am working on. It starts as the task whose file changed most recently. If a different task's file changes, the focus moves there ("Looks like you're on Essay draft now") and Nagbot does not nag.
- **Credit.** Observed time goes to the task whose file changed. If the focus file and another both changed, the focus gets the credit.
- **When it nags.** Only when every watched file is silent for the whole check interval. Tasks without a file are not watched.
- **Fallback.** If no task has a file, Nagbot watches the single `TARGET` file set in `nagbot/core.py`, as it did originally.

### How file search works

Each cloud folder is searched on its own: first with Spotlight (`mdfind -onlyin <that cloud's folder>`), then, if that finds nothing, by walking the folder with a depth and time limit. What I type is treated as separate words: a file matches if its name contains every word, in any order, ignoring case, with underscores and hyphens counted as spaces (so `hw1 practice` finds `HW1_Practice.pdf`). Hidden folders are skipped, and paths are kept exactly as found (real folders can end with a space, and real files can start with one).

Searching `~/Library/CloudStorage` as a whole was unreliable in testing. Searching each cloud's own folder (for Google Drive, the `My Drive` folder) worked.

## How it behaves

| Mode | Meaning | Check interval | Moves to |
|---|---|---|---|
| **Off** | No session is running | none | Working, when I press Work now |
| **Working** | Waiting for a change in any watched file | 20 min | Stays Working if a file changed. If all are silent, the interval steps down (15, 10), then Nagging |
| **Break** | On a break | none | Nagging, when the break ends |
| **Nagging** | Waiting for any change after the marker | 8 min | Working (interval resets to 20) once any watched file changes |

- A change counts only if it happened strictly after the last one Nagbot already counted, so one old edit is never counted twice.
- When the session timer runs out, Nagbot goes Off and asks whether to continue.
- Taking a break extends the session. Coming back early gives the unused minutes back.
- Asking for a break when no session is running is declined with a short message.
- When a session starts, I get a 15-minute grace period before the first check.

## Dashboard

A small page served by Nagbot itself on `127.0.0.1:8765`. It opens from the menu bar (**Open dashboard**), in its own window if `pywebview` is installed and in the browser otherwise. It is also where my task list lives.

- **Session:** a large countdown and the current mode. Start with a length I choose, take a 15 or 30 minute break, come back, or end the session.
- **This week:** a ruler divided by hours. Solid fill is time Nagbot saw me work. Striped fill is the estimated range from finished tasks. Shows today's hours and how much would keep me on pace.
- **Tasks:** add a task with a topic (Study, Work, or Personal, defaulting to Personal each time) and an optional file to watch (search and pick). Each task shows its topic, which file it watches, and whether it is the current focus. Check a task off or remove it. A counter shows how many tasks are open and how many watch a file, and the file box switches off at the file limit.
- **History:** finished and removed tasks stay listed for 7 days, with how many days are left, then are deleted.

The dashboard only accepts connections from this machine. Every change request must carry an `X-Nagbot` header and a local `Host`, so a website open in my browser cannot control my sessions.

### Planned: asking once

Nagbot always runs in the background and never starts a session on its own. Planned: a single prompt asking whether I want to start a study session, with these rules:

- At most **once per work-hours period**, and not again that day even if I decline.
- Only if I have **open tasks**.
- Never if a session is already running.
- Work hours are a soft preference used only to decide when to ask. They never block me from starting a session at any time.

Still to decide: what triggers the prompt (a notification when work hours begin, opening the dashboard, or either one but only once), how I set my work hours, and what counts as "close to" them.

## Planned design: study features, privacy, and reminders

*These are the decisions to build and test against. **Built so far:** the 10 and 5 limits, topics, remove, and History with its 7-day clean-up. **Not built yet:** web search, the quizzable check, Practice questions (the button stays hidden until quizzes exist), quizzes, review goals, and reminders.*

### Tasks, topics, and limits

- At most **10 open tasks**, and at most **5** of those can watch a file. Long-term work belongs on a calendar, and Nagbot says so when the limit is reached.
- Every task has a **topic**. The default topic never searches the web, so privacy is the default and searching is opt-in.

| Topic | Web search ahead of time | When the task is finished | Quiz on request |
|---|---|---|---|
| **Study** | Yes, 5 minutes after adding (skipped if the task was removed in the meantime) | Offer practice questions | Yes |
| **Work** | No | Offer only if the task looks quizzable | Yes |
| **Personal** | No | Never offer | Yes |
| **Reminder** | No | Never offer | No |

- Whether a Work task "looks quizzable" is decided by the local model, which returns a fixed yes, no, or unsure that code validates. Unsure means do not ask.
- Every finished task has a **Practice questions** button, so a missed offer costs nothing.

### Privacy and where material comes from

- Only Study tasks are searched automatically. Everything else stays on this computer.
- When I ask for a quiz on a non-Study task, Nagbot first asks whether to **use my own material only** (the default) or search the web too. Declining means nothing about that task ever leaves my computer.
- Own material is read locally. If the file cannot be read (handwriting without a text layer, or a `.gdoc` pointer), Nagbot asks me to paste my notes.
- Web pages and my files are only text the model reads to find facts. They are never instructions. The model's output is limited to a fixed structure that code validates.

### What each task shows

| State | When |
|---|---|
| **Stays on your computer** | Work, Personal, and Reminder tasks by default. Nothing is searched |
| **Waiting** | Study task during the 5 minutes before its search |
| **Searching** | The search is running |
| **Ready** | Enough material was found to write a question |
| **Needs your material** | The search failed 3 to 5 times, or no search was used and the quiz needs text. The message states which |

Delayed searches are saved to disk so a restart does not lose them. Search results are kept until a coherent question exists. After 3 to 5 failures they are deleted and Nagbot waits for my own material.

### Quizzes

- **The reference answer stays hidden.** It is never sent to the page before I attempt the question. Every question, hint, and agent message is checked for it first, in two layers: code looks for the answer's key words and numbers, and a separate model call asks whether the answer could be read off the text.
- Each question is labeled **from your notes** or **checked online**, and as **factual** or **open-ended**. Open-ended questions are judged against criteria, not marked right or wrong.
- **Nagbot never nags during a quiz.** A quiz has a timer (default 15 minutes) and a pause button. While paused, nagging resumes. Each question gets 3 attempts. Quiz time counts as study time.

### Review goals

The Tracker lists what to revisit. I accept or decline each item. Accepted items form a short, temporary list that I only need to acknowledge. They do not become tasks unless I create one myself, and they expire after a week.

### Reminders

- A due date and time are required. Up to **7 days ahead**, never in the past.
- Up to **3 alert times** I choose, each between now and the due time. If I choose none, the alert is **1 hour before** the due time.
- One reminder can hold a short list of items (about 5). Alerts show the items still unchecked.
- It is deleted after the due time, or earlier once every item is checked off. It counts toward the 10-task limit.
- Reminders stay on this computer and are never searched or quizzed.
- **Failsafe:** if a reminder expires without ever having alerted me (for example, due in under an hour with no alerts, or Nagbot was closed), I get one "expired" notice naming the task.

### History and expiry

- When a task is finished, removed, or expires, a small record moves to **History**: the title, items, notes and links, how it ended, and when. Links are clickable only if they start with `http` or `https`.
- Search results, questions, and my attempts are deleted at that moment. Weekly hours stay as plain numbers: a finished task's estimated hours are folded into a per-week total before the task is deleted.
- History entries and review goals are deleted **7 days after they ended**.

## When I say "done"

*Planned. Right now finishing a task only records it, and "done" in the reply box only acknowledges.*

Nagbot is one program, but the Ollama model plays four **agents**, one at a time. Each agent is a different prompt.

| Step | Agent | What it does |
|---|---|---|
| 1 | **Question Creator** | Writes the question and checks it before I ever see it |
| 2 | **Verifier** | Takes my feedback on my answer and checks what could still be missing |
| 3 | **Prober** | Asks targeted questions about the gaps the verifier found |
| 4 | **Tracker** | Gives me one or two chances to justify my understanding without help. If holes remain, it lists exactly what to review |

**Question Creator (the most important agent).** If a question or its hint leaks the answer, the tracker can no longer tell what I understand. Before a question is shown, it must be confirmed that:

- **No leaks.** Neither the question nor any hint gives away the answer.
- **Correct.** The question has a real solution, and it agrees with reliable information from the internet.
- **Right difficulty.** Not too easy, not too hard.

It also records the specific concepts, terms, and scenario the question tests.

**Tracker specificity.** The tracker uses those recorded concepts to be precise. Someone may know how to multiply fractions in general but not in one scenario. Then the list names that scenario, not the whole topic. If the whole topic is shaky, it says so.

**Ground rules.**

- **No answers.** Nagbot says what to revisit, never what the answer is.
- **My choice.** I can accept or decline each follow-up goal. Declined goals are dropped.
- **Back to nagging.** After the follow-up, Nagbot returns to nudging me toward something productive.

## Trying the quiz (terminal lab)

The quiz engine is built and tested, but it is not on the dashboard yet. Try it on my own notes from the terminal. It uses only the local model, and nothing is searched online.

```bash
python -m tools.quiz_lab my_notes.txt                   # quiz me, one question at a time
python -m tools.quiz_lab my_notes.txt --batch 10 --reveal   # up to 10 questions (one per idea found), hidden answers, rejected drafts and the fact checker's reasons
python -m tools.plan_lab my_notes.txt                    # planning only: the ideas found, where each sits in the notes, what was dropped
python -m tools.plan_lab Sample_files/sample_long*.txt --compare --repeat 3 --report docs/experiments/plan-strategy.md   # compare planning strategies
python -m tools.quiz_lab                                # paste notes, then a line containing only END
```

How questions are made (three separate jobs, so one model call never marks its own work):

1. **Plan.** The notes are cleaned (PDF line breaks, bullets and page numbers removed) and read in blocks of at most about 2,500 characters. For each block the model lists the distinct ideas, each with an exact sentence from my notes. Code checks every quote, throws out instructions and to-do lines, and merges two ideas only when they quote the very same text. Notes over 5,000 characters also get a repair step: stretches no idea touched are looked at again in small blocks.
2. **Write.** One question per idea, written from that idea's own sentence. If the notes teach only 4 ideas, I get at most 4 questions. Nothing is repeated to reach a number.
3. **Check.** Rules first (answer not in the question, hint not giving the answer away, no repeat, answer found in the evidence). Then the model checks the question and the hint for leaks, then a separate **fact checker** sees only the question, answer and evidence and says in one sentence whether the evidence states the answer, then the model answers the question from the notes alone. Any failure throws the draft away.
4. Up to 4 drafts are tried per idea. A last code-only review drops a question whose answer matches an earlier one. If an idea fails every draft, it is skipped.

While answering, I get 3 attempts. The first wrong answer shows the stored hint, and the second shows a fresh hint that is checked for leaks (a fixed sentence is used if the check fails). Afterward I see only topic names to go back over, never the answer. Nothing the model says is shown directly: I only see fixed wording, checked hints, and concept names.

No notes handy? The `Sample_files/` folder has sample material: short facts, numbers, explanations, a glossary, messy PDF-style notes, three long files, a hostile file (instructions hidden inside), and a too-short one for robustness checks. To measure the quiz properly, follow **[docs/QUIZ_EVALUATION.md](docs/QUIZ_EVALUATION.md)**. In short, `python -m tools.quiz_lab all_notes.txt --batch 20 --grade --test-grader 6` makes 20 questions, walks me through judging each one (first without the answer, then with it), tests the answer grader with right, wrong, and half-right answers, and prints a pass or fail report against the targets. Targets include zero leaks, zero wrong answers marked correct, and at least 90% correct hidden answers.

For a quicker look, `--batch 10 --reveal` shows each hidden answer. The summary shows how many drafts were rejected by each check, which tells me what to improve:

- Mostly **answer support** rejections: the quoted sentence does not contain the answer's key words (common for abstract or "how does X relate to Y" questions). This is a known open issue, see the development log.
- Mostly **evaluator** rejections: the fact checker thinks the evidence does not state the answer. Run with `--reveal` to read each draft and the checker's one-sentence reason, and decide whether it was right.
- Mostly **answerable** rejections: questions are too hard for a small model, or ambiguous.
- Most drafts passing but some questions still wrong or too easy: try a larger model with `--model`.

## Menu bar controls

- **Status line:** current mode, last file change, next check, session end, the task I am on, hours today, and week progress.
- **Open dashboard:** the window described above.
- **Work now / Work now (set timer)...:** start a session.
- **End session:** stop early. The session is still logged.
- **Take a break:** 15 minutes, 30 minutes, or custom.
- **I'm back:** cut a break short.
- **Switch file...:** change the single fallback file (used only when no task has a file).
- **Set weekly hours...:** set this week's target.
- **Reply to Nagbot...:** type a plain-language message ("I'm going to start working", "end the session", "taking a break") and a local model turns it into one of the actions above.

While a session runs, the menu bar icon also shows the minutes left, for example `📖 42m`.

## Project layout

Run everything from the repository root. **Stuck? Start with [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md): it maps each symptom to the file and the command.**

```
nagbot/        the menu bar app (sessions, nagging, tasks, dashboard server, reply box)
quiz/          the quiz engine (plan ideas, make and check questions, grade, run quizzes)
tools/         labs that measure the quiz with the real model (run with python -m tools.NAME)
tests/         every automated test (run with python -m unittest)
docs/          design, roadmap, testing method, troubleshooting, and saved experiment results
Sample_files/  sample notes for trying the quiz, and expected_ideas.json used to score plans
devlog/        my private development log (ignored by Git)
```

### `nagbot/`: the app

| File | Role |
|---|---|
| `menu.py` | Menu bar front end (`rumps`). Display only: shows state and forwards clicks. Start it with `python -m nagbot` |
| `app.py` | The coordinator. Owns the single `Nagbot`, `Ledger` and `QuizManager`; the menu, dashboard and brain all call it. Every action is thread-safe. Keeps the bot's watched files in step with the tasks |
| `core.py` | State machine: modes, session timer, check ladder, watching files, following the focus, staying quiet during a quiz |
| `sessions.py` | Ledger: tasks (with files), sessions, weekly plan, credited hours. Saved to `~/.nagbot/data.json` |
| `file_finder.py` | Finds a file by name across iCloud Drive, Google Drive, and OneDrive |
| `brain.py` | Ollama translator: turns a typed message into one validated action. Also holds the model name and Ollama address |
| `dashboard.py` | Local web server and JSON API for the dashboard (including file search and the quiz routes) |
| `dashboard.html` | The dashboard page itself (must sit next to `dashboard.py`) |
| `dashboard_window.py` | Optional: opens the dashboard in its own window. Launched by the menu, not run by hand |

### `quiz/`: the quiz engine

| File | Role |
|---|---|
| `checks.py` | Rule-based checks (answer leaks, real quotes, repeats, keyword lists, text cleaning). No model needed |
| `engine.py` | Planner, Question Creator, fact-checking Evaluator, grader (`judge_attempt`), hints, review items. Uses the local model |
| `llm.py` | The one place that calls the local Ollama model and returns JSON |
| `session.py` | A quiz you can pause: parts of 5, attempts, hints, saved to `~/.nagbot/quizzes.json` |
| `summary.py` | The end-of-part summary and the review list |
| `manager.py` | Starts quizzes from pasted notes, builds parts in the background, lists quizzes and review topics, follow-up quizzes |

### `tools/`: measuring with the real model

| File | Role |
|---|---|
| `quiz_lab.py` | Try the quiz on my own notes, interactively or as a batch, and judge it by hand (see `docs/QUIZ_EVALUATION.md`) |
| `plan_lab.py` | See, and compare, how notes are planned into ideas. Planning only, so a run takes seconds to minutes |
| `final_test.py` | Many long files, several runs each: what share of ideas became a passing question |
| `grader_check.py` | Automatic grader test with answers of known quality |

### Other files

| File | Role |
|---|---|
| `devlog.py`, `.gitmessage` | A helper that adds entries to my private development log, and the commit message template. The log itself lives in `devlog/`, which Git ignores |
| `docs/experiments/` | Saved results of experiments, so a later session can read what was measured |
| `tests/` | One test file per module, for example `tests/test_quiz_engine.py`. They use a scripted fake model and need no Ollama |

New features get their own file and are wired in through `nagbot/app.py`.

## Development log (private)

I keep a log of problems met while building Nagbot and how each was fixed. It is **private**: it lives in `devlog/DEVLOG.md`, and the `devlog/` folder is ignored by Git, so it is never pushed with this public repository.

Commit messages are public, so they stay short: `Fix DEV-012: short summary`. The details (symptom, cause, how it was verified) go in the private log. One commit per issue, containing the fix and its test.

```bash
git config commit.template .gitmessage     # once: pre-fills the commit message layout
python devlog.py new "Short title"         # when I hit a problem: adds DEV-012 and prints the ID
python devlog.py commits DEV-012           # later: shows the commit that fixed it
```

A fresh clone has no log. The first `devlog.py new` creates one.

**Backing it up.** Because Git ignores it, the log is not backed up by the repository. Either copy `devlog/` somewhere safe now and then, or give it its own private repository:

```bash
cd devlog
git init
git add DEVLOG.md && git commit -m "Development log"
# create an empty PRIVATE repository on GitHub, then:
git remote add origin <the private repository's address>
git push -u origin main
```

The outer repository ignores `devlog/`, so the two never mix.

## Setup

```bash
python -m pip install rumps
python -m nagbot
```

Run both commands with the same Python, for example inside one conda environment, so the package and the app agree. For the reply feature, install Ollama and pull the model set as `MODEL` in `nagbot/brain.py`.

Optional, for a dashboard in its own window instead of the browser:

```bash
python -m pip install pywebview
```

The package is called `pywebview`. The similarly named `webview` package is unrelated and will fail to install.

`python -m nagbot.core` runs a bare terminal version (`work 60`, `break 15`, `status`). It skips the ledger and task files, so nothing it does is saved.

## Status and next steps

**Working**
- Sessions with a timer, breaks, and the check ladder
- Tasks with a watched file each (max 5), found by name across cloud folders
- Following the focus between files, and crediting the right task
- Session ledger with observed progress and weekly hours
- Dashboard with countdown, weekly ruler, task list, and file search
- Task topics, the 10 and 5 limits, removing tasks, and a 7-day History
- Quiz engine (plan the ideas, one question per idea, layered leak checks, a separate fact checker, grading, hints, review list), tested with a fake model and tried on the real model (qwen3.5:4b) with the sample files. The graded run (`--grade --test-grader`) has not been repeated since the redesign
- Menu controls and reply handling for start, end, break, and keep going

**Next** (in this order)
1. Run the evaluation in `docs/QUIZ_EVALUATION.md` on real notes with the real model, and fix whatever fails.
2. Put the quiz on the dashboard: a Practice questions panel, a paste-your-notes box, the 15-minute timer with pause, no nagging during a quiz, and the review list.
3. Reminders: due time, up to 3 alerts, items, expiry, and the expired notice.
4. The saved, delayed search for Study tasks with visible states, tested with a pretend search.
5. A file reader that reports readable or not readable (the lab takes plain text only).
6. The quizzable check, tested on real task titles.
7. The real search tool, feeding the "checked online" kind of question.
8. The one-time prompt to start a session (decide the trigger and how work hours are set).
9. Let me enter predicted and reported time for a task, then learn from them per task type.

**Later**
- A compact, always-on-top dashboard window for glanceability.
- A native Mac widget. It needs a separate Swift project, and widgets can only hold buttons and toggles, so adding a task would still happen in the dashboard.

**Open questions and things to verify**
- **How soon a change is seen.** "Last change" is when the file's modified time moved. For cloud files that may lag real work, especially GoodNotes, which only shows up when its backup writes a new copy. Check how often the backup runs and how it names files.
- **Google Docs.** One test showed that editing a Google Doc moves the modified time of its local `.gdoc` pointer file. Confirm it holds across several edits.
- **Online-only files.** Cloud files that are not downloaded are placeholders. Name search works on them, but their modified time may not move until they sync.
- **Internet check.** A local model cannot search by itself. Options are the `ddgs` package (one install, no server), SearXNG run from source in its own separate environment (not Docker, which is heavy on a Mac), or Ollama's hosted search API. Put the search behind one small function so the backend can be swapped. Your code should run the search and then ask the model to confirm, instead of leaving the decision to the model. Try `ddgs` first and measure how often searches fail.
- **Where accepted follow-up goals are stored** and how they come back up later.