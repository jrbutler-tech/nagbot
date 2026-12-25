# Troubleshooting and "where do I look?"

Run every command from the repository root. Python files live in four folders:

| Folder | What is in it |
|---|---|
| `nagbot/` | The menu bar app: sessions, nagging, tasks, the dashboard server, the reply box |
| `quiz/` | The quiz engine: planning, making and checking questions, grading, pausable quizzes |
| `tools/` | Labs that measure the quiz with the real model (`python -m tools.NAME`) |
| `tests/` | The automated tests (`python -m unittest`) |

Start any investigation by running the tests. They need no Ollama and take under a second:

```bash
python -m unittest                      # everything
python -m unittest tests.test_quiz_engine   # one file
```

## By symptom

### The app

| Symptom | Look in | Try |
|---|---|---|
| The menu bar app won't start | `nagbot/menu.py` | `python -m nagbot`. Read the traceback. `python -m pip install rumps` with the same Python you run it with |
| It nags too soon, too late, or not at all | `nagbot/core.py`, the `_tick` method and the `LADDER` setting | `nagbot/core.py` only looks at the modified time of the watched files. Check which file is watched (the dashboard shows it) |
| It nags while I am answering a quiz | `nagbot/core.py`: `quiz_activity`, `quiz_paused`, `QUIZ_BUSY_MINUTES` | `tests/test_quiz_dashboard.py`, class `Quiet` |
| Hours, weekly total or History look wrong | `nagbot/sessions.py` | The data is in `~/.nagbot/data.json` (back it up before editing) |
| A task action fails with a message | `nagbot/app.py`, the method named in the dashboard route | The message text is written there, so search for it |
| Task limits (10 open, 5 watching) | `MAX_OPEN_TASKS` and `MAX_WATCHED_TASKS` in `nagbot/app.py` | |
| File search finds nothing | `nagbot/file_finder.py` | It uses Spotlight (`mdfind`) first, then walks the cloud folders |
| The reply box does the wrong thing | `nagbot/brain.py` | Check Ollama is running: `ollama list`. The model name is `MODEL` in `nagbot/brain.py` |

### The dashboard

| Symptom | Look in | Try |
|---|---|---|
| The page is blank or won't load | `nagbot/dashboard.py` (`PAGE`, `PORT` 8765) and `nagbot/dashboard.html` | Open the printed address. If the port is taken the server picks another and the menu shows it. A 403 means a wrong `Host` or a missing `X-Nagbot` header |
| A button shows "Lost contact with Nagbot" | `nagbot/dashboard.py` | The page polls `/api/state` every 3 seconds. Is the app still running? |
| A request returns a 400 error | `_route` in `nagbot/dashboard.py` (checks the input) then `nagbot/app.py` (the rule) | The error text names the rule |
| Something looks wrong on screen | `nagbot/dashboard.html` (CSS at the top, script at the bottom). The quiz panel code is under `// ---- quizzes ----` | Open the browser's console |

### The quiz

| Symptom | Look in | Try |
|---|---|---|
| "The local model isn't available" | `quiz/llm.py`, `nagbot/brain.py` (`MODEL`, `OLLAMA_URL`) | `ollama list`, then `ollama run qwen3.5:4b` once to confirm it loads |
| A quiz is stuck on "Preparing questions" | `quiz/manager.py` (`_plan_and_build`, `_build`) | The quiz record in `~/.nagbot/quizzes.json` has a `phase` and a `note`. Planning big notes takes minutes |
| The quiz says it couldn't make questions | Run the planner alone | `python -m tools.plan_lab FILE`: how many ideas, and which lines were dropped. Then `python -m tools.quiz_lab FILE --batch 5 --reveal` shows every rejected draft and why |
| Very few questions come out | `quiz/engine.py` (the checks, in `create_question`), `quiz/checks.py` | `--reveal` above. The top rejection is usually "answer support" (the evidence does not contain the answer). The rules are in `quiz/checks.py` |
| A question gives the answer away | `quiz/checks.py` (`answer_leaks`, `hint_leaks`) and the model leak check in `quiz/engine.py` | Add a test in `tests/test_quiz_checks.py` first, then fix |
| A question's answer is wrong | The fact checker in `quiz/engine.py` (`_evaluator_supports`) and the blind-solve check (`_blind_solve`) | `--reveal` shows the fact checker's one-sentence reason for each draft |
| Grading is wrong (right answer marked wrong, or the reverse) | `quiz/engine.py`, `judge_attempt` | `python -m tools.grader_check Sample_files/sample_long_chem.txt --batch 8` tests answers of known quality. See [TESTING.md](TESTING.md) |
| My progress in a quiz was lost, or won't resume | `quiz/session.py` (`QuizStore`) | The file is `~/.nagbot/quizzes.json`. It is written whole after every answer |
| The summary or review list is wrong | `quiz/summary.py` | `tests/test_quiz_summary.py` |
| An idea never becomes a question | `RETRY_LIMIT` in `quiz/session.py` | After that many tries it is let go and not offered again |

### Planning notes into ideas

| Symptom | Look in | Try |
|---|---|---|
| Ideas are missing from long notes | `quiz/engine.py`: `plan_topics`, `BLOCK_CHARS`, `REPAIR_ABOVE_CHARS` | `python -m tools.plan_lab FILE` shows blocks, coverage and any stretch no idea touches |
| Pasted PDF text produces nothing | `clean_notes` in `quiz/checks.py` | Hyphen breaks, page headers and bullets are handled there |
| Instructions or to-do lines become questions | `looks_like_noise` in `quiz/checks.py` | |

## How do I...

| Task | How |
|---|---|
| Run the app | `python -m nagbot` |
| Run all tests | `python -m unittest` |
| Try the quiz on my notes | `python -m tools.quiz_lab my_notes.txt` (or `--batch 10 --reveal`) |
| Measure the quiz at scale | `python -m tools.final_test Sample_files/sample_long*.txt --runs 2 --batch 10` (see [TESTING.md](TESTING.md)) |
| See how notes are planned | `python -m tools.plan_lab FILE` |
| Add a feature | Give it its own file, wire it in through `nagbot/app.py`, write the tests first ([DEVELOPMENT.md](DEVELOPMENT.md)) |
| Find where something was decided | [DESIGN.md](DESIGN.md) (decisions D1 onward), [ROADMAP.md](ROADMAP.md) (what is next), [quiz-summary-design.md](quiz-summary-design.md) (parts, pausing, review) |
| Find how a problem was fixed | `git log --grep "DEV-NNN"`. The private log with the details is `devlog/DEVLOG.md` |
| Commit | Message starts `Fix DEV-NNN:`. The template is `.gitmessage` |

## Where data and settings live

| What | Where |
|---|---|
| Tasks, sessions, weekly plan | `~/.nagbot/data.json` |
| Quizzes in progress, with their progress | `~/.nagbot/quizzes.json` |
| The model name and address | `MODEL`, `OLLAMA_URL` in `nagbot/brain.py` |
| How much text the model sees | `NUM_CTX` in `quiz/llm.py` (4096) |
| Check-in timing | `LADDER` in `nagbot/core.py` (20, 15, 10, then every 8 minutes) |
| Quiz part size, attempts, expiry | `PART_SIZE`, `MAX_ATTEMPTS`, `EXPIRY_DAYS` in `quiz/session.py` |
| How much pasted text is accepted | `MIN_NOTES_CHARS`, `MAX_NOTES_CHARS` in `quiz/manager.py` |
| Saved experiment results | `docs/experiments/` |
| Sample notes and the expected-ideas list | `Sample_files/` |
