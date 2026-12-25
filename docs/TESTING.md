# How the quiz was tested

This records the testing method, not just the results, so a later session can repeat it and trust (or distrust) the numbers. Results themselves live in [experiments/](experiments/) and in the private development log. The commands are in [QUIZ_EVALUATION.md](QUIZ_EVALUATION.md) and [DEVELOPMENT.md](DEVELOPMENT.md).

## Two kinds of test

| Kind | Needs the model? | Answers | Where |
|---|---|---|---|
| **Unit tests** | No. A scripted fake model stands in. | Does the code do what we designed, including on bad input? | `test_*.py`, run with `python -m unittest` |
| **Real-model runs** | Yes (Ollama, `qwen3.5:4b`, 4096-token context). | How well does the whole thing work with the actual small model? | `tools/plan_lab.py`, `tools/quiz_lab.py`, `tools/final_test.py`, `tools/grader_check.py` |

Unit tests prove the checks fire. They say nothing about how often the real model gives drafts that pass. Only the real-model runs say that, and the model is **different on every run** (the same prompt once gave 11, 16 and 16 ideas), so no real-model conclusion rests on one run.

## Unit tests (134 at the time of writing)

The fake model hands the pipeline bad drafts on purpose: the answer inside the question, invented evidence, an answer the evidence does not contain, malformed replies, cut-off replies. Each one must be caught before a person would see it. They also cover: planning (blocks, quote ranges, cut-off recovery, repair, conservative merging, spread across the notes), the fact checker, grading (blank answers, keyword lists, "the model alone says correct"), the final-test report logic, and the quiz record (`tests/test_quiz_session.py`: parts of 5, replacement, three attempts, hints, pause and resume after a restart, the page never receiving the answer).

Two habits worth keeping:
- A test for a bug should fail before the fix and pass after.
- A fake that returns the same draft every time hides repeat bugs, so fakes return different questions.

## Real-model runs

### What "success" means

The final test's success rate is **questions that passed every check divided by ideas tried**. A question that fails all its drafts is simply not shown, so this is the share of attempts that reach a student. The target is 85%. **A pass means the checks accepted a question, not that a person judged it good.** Every passing question is written out with its hidden answer, evidence, the fact checker's reason, and blank leak / right / clear boxes so a person can judge a sample.

### The tools

- **`tools/plan_lab.py`**: planning only (no questions). `--compare --repeat 3` runs each strategy on each file and scores the ideas found against `Sample_files/expected_ideas.json`, which is a hand-written list of ideas each file should yield. Used to choose blocks plus repair above 5,000 characters.
- **`tools/quiz_lab.py --grade [--test-grader N]`**: the interactive, human-judged run. A person marks each question for leaks, correctness and clarity, and types right, wrong and half-right answers to test the grader. It checks against numeric targets (zero leaks, zero wrong answers marked correct, 90% correct hidden answers, and others).
- **`tools/final_test.py`**: many long files, several runs each, one report. Rewrites its report after every run, so a long run can be stopped without losing results.
- **`tools/grader_check.py`**: an automatic grader test for when nobody is there to type answers. It submits answers of known quality to `judge_attempt`: the reference answer and the evidence sentence (should be correct), and another question's answer, "I don't know", the question typed back, a list of the evidence's words, a negated answer, and the reference with one word flipped to its opposite (should not be correct). It can also reuse questions saved by `tools/final_test.py` (`--stored`), which gave 217 questions without regenerating them. It cannot test half-right answers or a student's own wording.

### The sample files

`Sample_files/` has short notes (facts, numbers, explanations, glossary, messy, hostile with prompt-injection text) and long ones (about 3,500 to 18,000 characters): chemistry, history, mixed topics, a repeated-topics file, a noisy file with planners and shopping lists mixed in, a bigger noisy file, a slide-outline file, a PDF-style file with broken hyphens and page headers, formulas-heavy physics, and a seven-subject stack. They were chosen because multi-page notes are the expected typical use: the same topics repeated, a mix of topics, and content that does not apply.

### Rules we followed

1. **Repeat before concluding.** One run of one file is noise. A single run once suggested repair cost 60 to 100% more calls for no gain; three repeats showed it helps on notes over about 6,000 characters. The same lesson held for the grader and blind-solve tests.
2. **Change one thing, compare on the same files.** For the blind-solve change the old check was restored through a temporary wrapper script (taken from the last commit, so the repository stayed untouched), and both versions ran the same four files three times.
3. **Look at the rejection reasons, not only the rate.** "Answer support" is about two thirds of all rejected drafts. Knowing which check rejects decides whether a change could possibly be the cause (the blind-solve check runs after answer support, so it cannot explain a rise in answer-support rejections).
4. **Test the dangerous direction.** The serious grader error is marking a wrong answer correct, so the grader checks target 0 wrong answers marked correct and use cheating answers (keyword lists, the question echoed back, negations, one flipped word).
5. **Record failures.** Each problem gets a devlog entry (`DEV-NNN`) with symptom, cause, fix and how it was verified, and the commit message starts `Fix DEV-NNN:`.

### What the numbers were (2026-12-23 to 25)

| Test | Result | Caveat |
|---|---|---|
| Final test, 11 long files x 2 runs | 220 of 251 ideas passed (88%, target 85%). Four files below 85% (history, noisy, noisy_big, multisubject). | Capped at 10 questions per run. Per-file results swung up to 29 points between two runs. |
| Grader check (automatic) after grading was made model-only | Right answers marked correct 267 of 267. Wrong, negated, flipped-word and cheating answers marked correct 0 of 156 (120 in the 3-file run, 36 flipped-word cases in the stored run). | Before the fix a keyword list was marked correct 13 of 24 times. Half-right and own-wording answers untested. |
| Blind-solve A/B, 4 files x 3 runs | Old overlap check 120 of 150 (80%); model-always-judges 114 of 150 (76%). | Difference is within run noise (about 4 points on 150 ideas). Both arms were under the earlier 85%, so that earlier figure was a good stretch. |

## Checking screens

The dashboard has no automated browser tests. Screens are checked by hand: a throwaway script (kept outside the repository) starts the real dashboard with a pretend model, so the quiz screens can be driven in a browser without Ollama. Doing this found a real bug that the unit tests had missed: the answer reply's `state` key was overwritten by the dashboard snapshot, so the page could not tell when a quiz was done. It also showed that a finished quiz was displaying the source sentences of topics that would be asked next. Both are fixed and now have tests.

## What is not tested

- **A person's view of question quality.** Nobody has marked the questions in `final-test-questions.md` yet. The 88% is a measure of checks passed. A sample of about 30 questions across files should be judged by hand.
- **The fact checker's vetoes.** Their reasons are recorded but nobody has read them to see whether they were right.
- **Half-right answers, synonyms and a student's own wording** in the grader (needs `tools/quiz_lab.py --grade --test-grader`).
- **The dashboard quiz screens with the real model** (they were driven only with a pretend model), automated browser tests, the menu bar app, and real Spotlight search.
- **More than 3 to 4 runs per file.** Confidence intervals are wide; with 150 ideas per arm, a 4-point difference cannot be told from noise.
- **Other models and larger contexts.** Everything above is `qwen3.5:4b` at 4096 tokens.

## Reproducing a run

```bash
python -m unittest                                    # all unit tests (the tests/ folder), no model
python -m tools.plan_lab --compare --repeat 3 --report docs/experiments/plan-strategy.md
python -m tools.final_test Sample_files/sample_long*.txt --runs 2 --batch 10
python -m tools.grader_check Sample_files/sample_long_chem.txt Sample_files/sample_long_physics.txt --batch 8
python -m tools.grader_check --stored docs/experiments/final-test-questions.md --report docs/experiments/grader-check-stored.md
python -m tools.quiz_lab Sample_files/sample_long_chem.txt --batch 10 --grade --test-grader 5     # a person judges
```

A long run takes 5 to 9 minutes per file per run (planning 1 to 4 minutes, plus about 30 seconds per question). Stop only the processes you started.
