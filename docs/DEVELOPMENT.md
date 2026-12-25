# Development

How to work on Nagbot: environment, tests, commits, and the private log. Looking for where something lives, or chasing a symptom? See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Environment

Use **one** Python environment for both installing and running, for example a single conda environment. Install with `python -m pip install ...`, which puts a package where that `python` looks. If the editor says a package can't be found, it is probably using a different environment than the terminal.

Needs macOS and Python 3.10 or newer. The environment folder (`.conda/`) is ignored by Git.

## Tests

```bash
python -m unittest -v
```

No Ollama or network is needed. The model calls are tested with a scripted fake model that supplies bad drafts on purpose. What the suite doesn't cover (the menu bar app, real Spotlight search, the real model) is listed in [DESIGN.md](DESIGN.md#6-testing).

`python -m nagbot.core` runs a bare terminal version (`work 60`, `break 15`, `status`). It skips the ledger and task files, so nothing it does is saved.

How each test was run, what the numbers mean and what is **not** tested is recorded in [TESTING.md](TESTING.md).

To measure the real model, follow [QUIZ_EVALUATION.md](QUIZ_EVALUATION.md). It uses `tools/quiz_lab.py` and the notes in `Sample_files/`.

To look at, or compare, how notes are planned into ideas without writing questions, use `tools/plan_lab.py` (see [QUIZ_EVALUATION.md](QUIZ_EVALUATION.md)). A comparison run takes 30 to 60 minutes and writes its results to `docs/experiments/`, so a later session can read what was measured. **The model gives different plans from run to run** (the same prompt gave 11 and 16 ideas once), so use `--repeat 3` or more before concluding that one strategy is better. `Sample_files/expected_ideas.json` is the author's list of ideas each file should yield, and is used only to score plans.

## Adding a feature

1. Give it its own file, and wire it in through `nagbot/app.py`. The menu, dashboard, and reply box hold no logic.
2. Write tests first when you can, and keep model calls behind the `llm` argument so a fake model can stand in.
3. Update [ROADMAP.md](ROADMAP.md): tick the box only when every part of "Done when" is true.
4. If you made a design choice worth explaining, add it to [DESIGN.md](DESIGN.md) with the alternatives you rejected.

## Commits

One issue per commit, containing the fix and its test. Start the message with `Fix DEV-NNN:` followed by a short summary. Commit messages are public, so keep them short. Details belong in the private log.

```bash
git config commit.template .gitmessage     # once: pre-fills the message layout
```

If a commit mixes two fixes, split it with `git add -p`.

## The private development log

Problems met while building, and how each was fixed, are kept in `devlog/DEVLOG.md`. The `devlog/` folder is **ignored by Git**, so the log is never published. The file name `DEVLOG.md` is ignored anywhere in the project too, so a stray copy can't be committed. A test checks that these rules really work.

```bash
python devlog.py new "Short title"         # adds the next entry (DEV-012...) and prints its ID
python devlog.py commits DEV-012           # shows the commit tagged with that ID
```

A fresh clone has no log. The first `devlog.py new` creates one. Write the symptom before changing anything. Then fix it, finish the entry (cause, fix, how it was verified), and commit the fix with `Fix DEV-012:`.

### Backing it up

Git ignores the log, so the repository doesn't back it up. Either copy `devlog/` somewhere safe now and then, or give it its own **private** repository:

```bash
cd devlog
git init
git add DEVLOG.md && git commit -m "Development log"
# create an empty PRIVATE repository on GitHub, then:
git remote add origin <the private repository's address>
git push -u origin main
```

The outer repository ignores `devlog/`, so the two never mix.

## What stays out of the repository

The `.gitignore` keeps these out: the environment (`.conda/`), caches, personal notes (`private_notes/`, `notes*.txt`, `all_notes.txt`, `my_notes.txt`), filled-in evaluation records that quote personal notes (`evaluations/private/`), and the development log. The sample notes in `Sample_files/` are written for the project and are fine to publish.
