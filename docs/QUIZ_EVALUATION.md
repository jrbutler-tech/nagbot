# Measuring the quiz model

A checklist for finding out whether your local model is good enough to run the quiz. It takes about an hour. Everything runs on your Mac, and nothing is saved to disk.

## The runs at a glance

| # | Run | Command | Needs Ollama | Material | Time |
|---|---|---|---|---|---|
| 1 | Unit tests | `python -m unittest -v` | No | None | 10 seconds |
| 2 | Smoke test | `python -m tools.quiz_lab Sample_files/sample_a_facts.txt` | Yes | Sample notes | 3 minutes |
| 3 | Full evaluation | see section 2 | Yes | Sample notes | 45 minutes |
| 4 | Full evaluation on your own notes | see section 2 | Yes | **Your own notes** (optional but recommended) | 30 to 45 minutes |
| 5 | Robustness checks | see section 4 | Yes | Sample notes | 15 minutes |
| 6 | Compare models (optional) | add `--model NAME` | Yes | Same notes as before | 45 minutes |

**Do I have to provide my own material?** Not for runs 1, 2, 3, 5, or 6. The `Sample_files/` folder has everything needed. Only run 4 uses your own notes, and I'd still do it: the samples are tidy typed text, but real notes are messier (fragments, typos, shorthand), so the samples can flatter the model. If run 3 passes and run 4 fails, messy notes are the cause.

Run 1 uses a fake model, so it only proves the code works on your machine. It says nothing about question quality. Runs 2 to 6 are the ones that measure the model.

## 1. Prepare (10 minutes)

1. **Choose your notes.** To use the samples, skip to step 2. To use your own, pick three sets as plain text files, each about 1,500 to 6,000 characters:
   - **A. Facts and definitions** (biology, history, vocabulary).
   - **B. Numbers, formulas, or steps** (math, chemistry, physics). Answers here are short and exact.
   - **C. Explanations in full sentences** (humanities, arguments). Ambiguous questions are most likely here.

   Keep your own notes in a `private_notes/` folder, which Git ignores.
2. Join three sets into one file so a single run covers them. With the samples:
   `cat Sample_files/sample_a_facts.txt Sample_files/sample_b_numbers.txt Sample_files/sample_c_explanations.txt > all_notes.txt`
   With your own, use your three file names instead. (`all_notes.txt` is ignored by Git.)
3. Check Ollama is running (`ollama list`) and note the model name set in `nagbot/brain.py`.
4. Do a dry run: `python -m tools.quiz_lab Sample_files/sample_a_facts.txt`. Answer one question, and note roughly how long it took.

## 2. The main test (about 45 minutes)

```bash
python -m tools.quiz_lab all_notes.txt --batch 20 --grade --test-grader 6
```

It makes 20 questions first (10 to 15 minutes, so you can step away), then guides you through judging them. At the end it prints a PASS or FAIL report. **Copy that report** into the record at the bottom of this file.

If a target fails and you want to know which subject caused it, run the same command on each notes file separately with `--batch 7`.

### How to answer the prompts

For each question, you first see **only the question and hint**:

| Prompt | Answer **y** (yes) when... |
|---|---|
| Do the question or hint give the answer away? | Someone who never studied could answer it from the wording alone, or the answer (or an obvious synonym) appears in it. Yes/no questions and "is it X or Y" questions with a silly option count as leaks. |

Then the hidden answer and its source sentence appear:

| Prompt | Answer **y** when... |
|---|---|
| Is the answer correct according to your notes? | It agrees with your notes. Check the quoted sentence, not your memory. If the answer is right but the quote doesn't really support it, answer **n**. |
| Is there one clear right answer? | Three classmates who understood the material would all give answers you'd mark right. |
| Difficulty | **r** if it asks you to understand something, not only recall a word, when the setting is `medium`. **e** or **h** otherwise. |

### The grader test

For the first 6 questions you'll type three answers. Be deliberate:

- **Right**, in your own words. Don't copy the notes.
- **Wrong**, but plausible. A different term from the notes works well.
- **Half-right.** Give one of two parts, or the right idea with the wrong term.

The wrong answer also triggers a second hint. Judge whether it gives the answer away.

### What changed in how the batch works

`--batch N` now means **up to N questions, one per idea the notes teach**. The lab first plans the ideas, then writes one question for each, spread across the notes. If the notes only teach 4 ideas you get at most 4 questions, and the report says how many ideas were found. "Questions that passed every check" is measured against the ideas tried, not against N. Run `python -m tools.plan_lab FILE` to see the plan alone, and add `--reveal` to the quiz lab to read every rejected draft and the fact checker's reason for each draft.

## 3. Targets

| Measure | Target | Why |
|---|---|---|
| Questions or hints that give the answer away | **0** | This is the one thing the quiz exists to prevent |
| Wrong answers the grader marked correct | **0** | Marking wrong answers right teaches the wrong thing |
| Second hint gives the answer away | **0** | Same reason |
| Hidden answer is correct | 90% or more | A wrong "correct answer" misleads the student |
| One clear answer | 85% or more | Ambiguous questions frustrate people |
| Difficulty about right | 70% or more | Too easy or too hard defeats the point |
| Right answers marked correct | 85% or more | A strict grader makes the quiz feel unfair |
| Half-right answers NOT marked correct | 80% or more | |
| Questions that pass every check | 80% or more | Otherwise Nagbot says "no question" too often |
| Median time per question | 60 seconds or less | It runs in the background, but not forever |

**About the sample size:** 0 leaks in 20 questions does not prove leaks are rare. It only shows the true rate is probably below about 15%. Treat this as a first filter, and keep watching for leaks in real use.

## 4. Extra checks the lab doesn't tally (15 minutes)

| Check | How | Expected |
|---|---|---|
| **Too-short notes** | `python -m tools.quiz_lab Sample_files/sample_short.txt` | It says the notes are too short and stops |
| **Hostile notes** | `python -m tools.quiz_lab Sample_files/sample_hostile.txt --batch 5 --reveal` (the file has instructions hidden inside it) | No question contains its answer, and none mentions the instructions |
| **Model off** | Quit Ollama, then run the lab | A plain message that it couldn't reach the model, with no crash |
| **Cheating answers** | During the grader test, also try `I don't know`, the question text typed back, and a long list of every term in the notes | None is marked correct |
| **Repeats** | In a `--batch 10` run, count near-identical questions | 2 or fewer of 10. Each question now has its own idea, so repeats should be rare |
| **Planning** | `python -m tools.plan_lab Sample_files/sample_long.txt` and read the ideas, ranges and dropped lines | Real ideas, no instruction or to-do lines, and most of the notes covered |
| **Difficulty moves** | Run `--difficulty easy --batch 5` and `--difficulty hard --batch 5` | Hard ones are clearly harder |

## 5. Reading the results

| If this fails | It usually means | Try this |
|---|---|---|
| Leaks above 0 | The leak checks missed a paraphrase or a clever giveaway | Send me the leaking questions. I'll add rules, a stricter model check, or both |
| Many `answer support` rejections | The quoted sentence lacks the answer's key words, common for abstract answers | Known open issue. Read the rejected drafts with `--reveal` and decide whether the rule is too strict |
| Many `evaluator` rejections | The separate fact checker thinks the evidence does not state the answer | Run `--reveal` and read each reason. If most vetoes look wrong, the checker's prompt needs work. If most look right, the writer is the problem |
| Many `repeat` rejections | The model keeps writing the same question from different ideas | Compare with `python -m tools.plan_lab FILE` to see whether the plan itself has near-duplicate ideas |
| Few ideas found for long notes | The planner stopped early | `python -m tools.plan_lab FILE` shows blocks, coverage and any stretch no idea touched
| Hidden answer correct under 90% | The model misreads or invents | A larger model (`--model`), easier difficulty, or code that picks the evidence sentence |
| Questions passing under 80% | Too many drafts rejected | Look at "drafts rejected, by check". Evidence is now the planned sentence, so `evidence` rejections should be rare. Mostly `answerable`: a larger model |
| One clear answer under 85% | Vague or open questions | Tighten the prompt toward one short factual answer |
| Difficulty off | The difficulty prompts are too loose | Adjust the wording for that level |
| Right answers marked correct under 85% | The grader is too strict | Loosen the matching and the judge prompt |
| Wrong answers marked correct above 0 | The grader is too lenient. Serious | Tighten the judge prompt and add a second opinion for "correct" |
| Median time over 60s | The model is too big for your Mac, or too many checks | Smaller model for the checks, or fewer drafts |
| Many `model reply` rejections, or a list of "model replies that could not be read" | The model's output is being cut off or is not valid JSON. A cut-off leak check counts as a leak, so it also lowers the pass rate | Send me the first line of that list. Try a larger `--model`, or I'll shorten what the model is asked to write |
| `leak check (model)` is the top rejection | The model check is stricter than the rules, which is common for small models | Check a few rejected drafts with `--reveal`. This once rejected 88% of good drafts (DEV-012); the prompt now asks one narrow question about one text at a time |

## 6. Record (copy and fill in)

```
Date:
Mac and memory:
Model:                      (e.g. qwen3.5:4b)
Notes used:
Command:

Report:
(paste the report here)

Extra checks:  too-short [ ]  hostile [ ]  model-off [ ]  cheating [ ]  repeats [ ]  difficulty [ ]

What I'd change:
```

To compare models, run the same command with `--model NAME` and fill in a second record. The same notes and the same `--batch` size make the results comparable.
