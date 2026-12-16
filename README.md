# Nagbot

A small accountability bot that lives in your Mac menu bar. It helps you start working, notices when you stop making progress, and nags you back to it. When there is nothing left to do, it stays quiet.

## Goal

**Keep me working on what I said I would, without me having to police myself.**

Nagbot should:

1. **Wake when there is something to do, and only then.** It starts when I press **Work now** (or, planned, when I change my checklist). If no tasks are open and no weekly hours are left, it stays off, even during my usual study hours.
2. **Detect real progress, not promises.** It watches a target file and treats a change as evidence of work.
3. **Escalate gently, then persistently.** If the file goes quiet, it checks in on a shrinking ladder (20, 15, 10 minutes), then nags every 8 minutes until it sees progress.
4. **Respect honest breaks.** A break pauses the nagging and extends the session by the time actually used.
5. **Track what I actually did.** Every session is logged, so my weekly hours reflect real work.
6. **Help me check that I understood.** When I finish a task, Nagbot can run a short follow-up (see [When I say "done"](#when-i-say-done)). It never gives answers, and I can decline anything it suggests.

Nagging is the main job. The follow-up is an optional way to grow, never something forced.

## Non-goals

- Not a time tracker for its own sake. Hours matter only because they help me stay on track.
- Not a full task manager. It cares that my tasks get done, not how they are organized.
- Not a surveillance tool. It looks at one file's modification time, nothing else.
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

By default, open tasks keep Nagbot awake even after the hours target is met (`OPEN_TASKS_KEEP_AWAKE` in `sessions.py`).

**What counts as work.** Two kinds of credit, stored separately:

| Source | How it is measured | Certainty |
|---|---|---|
| **Observed** | Time blocks where Nagbot saw the file change | Firm |
| **Estimated** | A finished task, credited with a range (reading: 2 to 3 hours) | Low and high |

Each finished task is credited with the larger of its observed and estimated time, never both, so nothing is counted twice.

**Estimating a task.** Three numbers are kept per task: Nagbot's *predicted* range, my *reported* time, and the *observed* time. If my report and the prediction are extremely far apart (a hard problem can easily take 5 hours instead of 1 to 2), Nagbot stops arguing about the number, credits only observed time, and focuses on the task itself: a debrief and a review of what is left.

## How it behaves

| Mode | Meaning | Check interval | Moves to |
|---|---|---|---|
| **Off** | No session is running | none | Working, when I press Work now |
| **Working** | Waiting for a change in the target file | 20 min | Stays Working if the file changed. If silent, the interval steps down (15, 10), then Nagging |
| **Break** | On a break | none | Nagging, when the break ends |
| **Nagging** | Waiting for any change after the anchor | 8 min | Working (interval resets to 20) once it sees a change |

- When the session timer runs out, Nagbot goes Off and asks whether to continue.
- Taking a break extends the session. Coming back early gives the unused minutes back.
- Asking for a break when no session is running is declined with a short message.
- When a session starts, I get a 15-minute grace period before the first check.

## When I say "done"

*Planned. Right now "done" only acknowledges.*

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

## Menu bar controls

- **Status line:** current mode, last file change, next check, session end, hours today, and week progress.
- **Work now / Work now (set timer)...:** start a session.
- **End session:** stop early. The session is still logged.
- **Take a break:** 15 minutes, 30 minutes, or custom.
- **I'm back:** cut a break short.
- **Switch file...:** point Nagbot at a different file.
- **Set weekly hours...:** set this week's target.
- **Reply to Nagbot...:** type a plain-language message ("I'm going to start working", "end the session", "taking a break") and a local model turns it into one of the actions above.

## Project layout

| File | Role |
|---|---|
| `nagbot_menu.py` | Menu bar front end (`rumps`). Display only: shows state and forwards clicks |
| `nagbot_app.py` | The coordinator. Owns the single `Nagbot` and `Ledger`; the menu and brain call it |
| `nagbot.py` | State machine: modes, session timer, check ladder, file watching |
| `sessions.py` | Ledger: tasks, sessions, weekly plan, credited hours. Saved to `~/.nagbot/data.json` |
| `nagbot_brain.py` | Ollama translator: turns a typed message into one validated action |
| `checklist.py` | *Planned.* Watches the goals file and reports changes |

New features get their own file and are wired in through `nagbot_app.py`.

## Setup

```bash
pip3 install rumps
python3 nagbot_menu.py
```

Keep all the files in one folder. For the reply feature, install Ollama and pull the model set as `MODEL` in `nagbot_brain.py`.

`python3 nagbot.py` runs a bare terminal version (`work 60`, `break 15`, `status`). It skips the ledger, so nothing it does is saved.

## Status and next steps

**Working**
- Sessions with a timer, breaks, file switching, and the check ladder
- Session ledger with observed progress and weekly hours
- Menu controls and reply handling for start, end, break, and keep going

**Next**
1. `checklist.py`: a goals file whose changes wake Nagbot. Decide where the checklist lives (a plain text or markdown file is simplest).
2. Question Creator, then Verifier, Prober, and Tracker, as separate prompts.
3. Calibration: learn from predicted, reported, and observed times per task type.

**Open questions**
- **Internet check.** A local model cannot search by itself. Options are Ollama's hosted search API (needs a free account and key) or a self-hosted SearXNG. The Question Creator should always run the search in code, then ask the model to confirm, instead of leaving the decision to the model.
- **Watched folder.** `TARGET` points at a folder. A folder's modified time usually changes only when files are added, removed, or renamed, not when one is edited in place. Verify that GoodNotes edits are detected, or point at a specific file.
- **Where accepted follow-up goals are stored** and how they come back up later.
