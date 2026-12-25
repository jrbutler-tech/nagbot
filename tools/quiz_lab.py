"""Try the quiz on your own notes, from the terminal. Nothing leaves your computer.

  python -m tools.quiz_lab my_notes.txt                      quiz yourself, one question at a time
  python -m tools.quiz_lab my_notes.txt --batch 10           make 10 questions and print statistics
  python -m tools.quiz_lab my_notes.txt --batch 10 --grade   ...then judge each one and get a pass/fail report
  python -m tools.quiz_lab my_notes.txt --batch 10 --grade --test-grader 5
                                                       ...and also test the answer grader on the first 5
  python -m tools.quiz_lab                                   paste notes, then a line containing only END

Other flags:
  --reveal             show the hidden answer and evidence while generating
  --difficulty easy|medium|hard
  --model NAME         use a different Ollama model for this run

The notes must be plain text. Nothing is saved to disk: copy the printed report if
you want to keep it. Press Ctrl-C while grading to stop early and see the report so far.
"""

import argparse
import statistics
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from quiz import llm
from quiz import engine
from tools.plan_lab import describe_plan
from quiz.engine import CreateResult, Verdict

ATTEMPTS = 3

# What counts as a success. Leaks must be zero: a leaked answer ruins the quiz.
TARGETS = {
    "completion": 0.80,        # share of requests that produce a question
    "correct": 0.90,           # share of questions whose hidden answer is right
    "clear": 0.85,             # share with one clear answer
    "difficulty": 0.70,        # share at about the right difficulty
    "grader_right": 0.85,      # right answers marked correct
    "grader_half_not_correct": 0.80,   # half-right answers NOT marked correct
    "median_seconds": 60,
}


@dataclass
class Tally:
    requested: int = 0
    accepted: int = 0
    seconds: list = field(default_factory=list)
    drafts: int = 0
    calls: int = 0
    rejections: Counter = field(default_factory=Counter)
    # unreadable model replies
    problems: Counter = field(default_factory=Counter)
    # human judgments, from --grade
    graded: int = 0
    leaks: int = 0
    correct: int = 0
    clear: int = 0
    difficulty: Counter = field(default_factory=Counter)
    # grader test, from --test-grader: what was typed -> verdict counts
    grader: dict = field(default_factory=lambda: {
                         "right": Counter(), "wrong": Counter(), "half": Counter()})
    hints_tested: int = 0
    hint_leaks: int = 0


def share(part: int, whole: int):
    return part / whole if whole else None


def report_lines(t: Tally, difficulty: str = "medium") -> list[tuple[str, str, bool]]:
    """(what was measured, the result, whether it meets the target). Pure, so it is testable."""
    lines: list[tuple[str, str, bool]] = []

    def add(label: str, text: str, ok: bool) -> None:
        lines.append((label, text, ok))

    if t.requested:
        s = share(t.accepted, t.requested)
        add("Questions that passed every check",
            f"{t.accepted} of {t.requested} ({s:.0%}), target {TARGETS['completion']:.0%}",
            s >= TARGETS["completion"])
    if t.seconds:
        median = statistics.median(t.seconds)
        add("Median time per question", f"{median:.0f}s, target {TARGETS['median_seconds']}s or less",
            median <= TARGETS["median_seconds"])
    if t.graded:
        add("Question or hint gave the answer away",
            f"{t.leaks} of {t.graded}, target 0", t.leaks == 0)
        s = share(t.correct, t.graded)
        add("Hidden answer is correct", f"{t.correct} of {t.graded} ({s:.0%}), target {TARGETS['correct']:.0%}",
            s >= TARGETS["correct"])
        s = share(t.clear, t.graded)
        add("One clear answer", f"{t.clear} of {t.graded} ({s:.0%}), target {TARGETS['clear']:.0%}",
            s >= TARGETS["clear"])
        right = t.difficulty["r"]
        s = share(right, t.graded)
        add(f"Difficulty about right (set to {difficulty})",
            f"{right} of {t.graded} ({s:.0%}); easy {t.difficulty['e']}, hard {t.difficulty['h']}, "
            f"target {TARGETS['difficulty']:.0%}",
            s >= TARGETS["difficulty"])
    right_tests = sum(t.grader["right"].values())
    if right_tests:
        ok_count = t.grader["right"]["correct"]
        s = share(ok_count, right_tests)
        add("Grader: right answers marked correct",
            f"{ok_count} of {right_tests} ({s:.0%}), target {TARGETS['grader_right']:.0%}",
            s >= TARGETS["grader_right"])
    wrong_tests = sum(t.grader["wrong"].values())
    if wrong_tests:
        bad = t.grader["wrong"]["correct"]
        add("Grader: wrong answers marked correct",
            f"{bad} of {wrong_tests}, target 0", bad == 0)
    half_tests = sum(t.grader["half"].values())
    if half_tests:
        not_correct = half_tests - t.grader["half"]["correct"]
        s = share(not_correct, half_tests)
        add("Grader: half-right answers NOT marked correct",
            f"{not_correct} of {half_tests} ({s:.0%}; {t.grader['half']['partial']} marked partial), "
            f"target {TARGETS['grader_half_not_correct']:.0%}",
            s >= TARGETS["grader_half_not_correct"])
    if t.hints_tested:
        add("Second hint gave the answer away", f"{t.hint_leaks} of {t.hints_tested}, target 0",
            t.hint_leaks == 0)
    return lines


def print_report(t: Tally, difficulty: str) -> None:
    lines = report_lines(t, difficulty)
    if not lines:
        return
    print("\n=== report against the targets ===")
    for label, text, ok in lines:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}: {text}")
    missed = sum(1 for _, _, ok in lines if not ok)
    print("\nEvery target was met." if not missed
          else f"\n{missed} target(s) missed. See the README for what to change.")


# ---------------- input helpers ----------------
def read_notes(path: str | None) -> str:
    if path:
        return Path(path).expanduser().read_text(errors="replace")
    print("Paste your notes. Finish with a line containing only END.")
    lines = []
    for line in sys.stdin:
        if line.strip() == "END":
            break
        lines.append(line)
    return "".join(lines)


def ask_yn(prompt: str) -> bool:
    while True:
        reply = input(f"  {prompt} (y/n) ").strip().lower()
        if reply in ("y", "n"):
            return reply == "y"


def ask_choice(prompt: str, letters: str) -> str:
    while True:
        reply = input(f"  {prompt} ").strip().lower()
        if reply and reply[0] in letters:
            return reply[0]


def show_trace(result: CreateResult, detail: bool = False) -> None:
    for r in result.rejections:
        print(f"    draft {r.draft} rejected: {r.check}: {r.reason}")
        if detail and r.text:
            print(f"        {r.text}")
    if detail:
        for draft, passed, said in result.evaluations:
            print(f"    draft {draft} fact checker: {'supported' if passed else 'NOT supported'}"
                  f" - {said or '(no reason given)'}")


def reveal(q) -> None:
    print(f"    [hidden] answer:   {q.answer}")
    print(f"    [hidden] evidence: {q.evidence}")
    print(f"    [hidden] concepts: {', '.join(q.concepts)}")
    print(f"    [hidden] hint:     {q.hint}")


# ---------------- interactive quiz ----------------
def quiz_one(notes: str, args, asked: list[str]) -> bool:
    print("\nPreparing a question (this can take a while on a laptop)...")
    started = time.time()
    result = engine.create_question(notes, args.difficulty, avoid=asked)
    seconds = time.time() - started
    if not result.question:
        print(
            f"No question passed every check after {result.drafts} drafts ({seconds:.0f}s).")
        show_trace(result)
        print("That is a valid outcome: Nagbot would ask for different or more material.")
        return False
    q = result.question
    asked.append(q.question)
    print(f"({seconds:.0f}s, {result.drafts} draft(s), {result.calls} model calls)")
    if args.reveal:
        show_trace(result)
        reveal(q)

    print(f"\nQuestion ({q.source}, {q.difficulty}):\n  {q.question}\n")
    verdicts: list[Verdict] = []
    hints: list[str] = []
    for attempt in range(1, ATTEMPTS + 1):
        typed = input(f"Your answer (attempt {attempt} of {ATTEMPTS}): ")
        last = engine.judge_attempt(q, typed)
        verdicts.append(last)
        if last.kind == "correct":
            print("Correct.")
            break
        if last.kind == "unclear":
            print("The grader's reply couldn't be read, so that attempt wasn't graded.")
        else:
            print("Partly there." if last.kind == "partial" else "Not quite.")
        if attempt < ATTEMPTS:
            # attempt 1 gets the stored, already-checked hint; later ones are written fresh
            hint = engine.next_hint(q, attempt, typed, hints, last.missing)
            hints.append(hint)
            print(f"Hint: {hint}")
    items = engine.review_items(q, verdicts)
    if items:
        print("\nWhat to go back over:")
        for item in items:
            print(f"  - {item}")
    if args.reveal:
        print(f"\n[hidden] the answer was: {q.answer}")
    return True


# ---------------- batch and grading ----------------
def grade_question(q, number: int, tally: Tally) -> None:
    """Judge a question the fair way: first without the answer, then with it."""
    print(f"\n--- question {number} ---")
    print(f"  Question: {q.question}")
    print(f"  Hint:     {q.hint}")
    leak = ask_yn(
        "Pretend you haven't studied. Do the question or hint give the answer away?")
    print(f"  Answer:   {q.answer}")
    print(f"  Evidence: {q.evidence}")
    correct = ask_yn("Is that answer correct according to your notes?")
    clear = ask_yn("Is there one clear right answer, with no real ambiguity?")
    level = ask_choice(
        "For someone who studied the notes, is it (e)asy, (r)ight, or (h)ard?", "erh")
    tally.graded += 1
    tally.leaks += leak
    tally.correct += correct
    tally.clear += clear
    tally.difficulty[level] += 1


def check_grader(q, tally: Tally) -> None:
    """Type answers of known quality and see what the grader says."""
    print("\n  Grader test. Type an answer of each kind (leave blank to skip).")
    for kind, prompt in (("right", "A RIGHT answer, in your own words"),
                         ("wrong", "A clearly WRONG answer"),
                         ("half", "A HALF-right answer")):
        typed = input(f"  {prompt}: ").strip()
        if not typed:
            continue
        try:
            verdict = engine.judge_attempt(q, typed)
        except llm.LLMError as err:
            print(f"    the grader failed ({err}); skipping this one")
            continue
        tally.grader[kind][verdict.kind] += 1
        print(f"    grader said: {verdict.kind}")
        if kind == "wrong":
            try:
                hint = engine.next_hint(q, 2, typed, [q.hint], verdict.missing)
            except llm.LLMError as err:
                print(
                    f"    the hint step failed ({err}); skipping the hint check")
                continue
            print(f"    second hint: {hint}")
            tally.hints_tested += 1
            tally.hint_leaks += ask_yn("Does that hint give the answer away?")


def run_batch(notes: str, args) -> None:
    tally = Tally()
    print(f"Reading the notes with {llm.MODEL} to find the distinct ideas...")
    plan_started = time.time()
    done = {"n": 0}

    def progress(topic, result) -> None:
        done["n"] += 1
        tally.requested += 1
        took = time.time() - done.setdefault("t", plan_started)
        done["t"] = time.time()
        tally.seconds.append(took)
        tally.drafts += result.drafts
        tally.calls += result.calls
        tally.rejections.update(r.check for r in result.rejections)
        tally.problems.update(result.problems)
        if result.question:
            print(f"#{done['n']} [{topic.label}] ok in {took:.0f}s, {result.drafts} draft(s): "
                  f"{result.question.question}")
            if args.reveal and not args.grade:
                show_trace(result, detail=True)
                reveal(result.question)
        else:
            print(f"#{done['n']} [{topic.label}] FAILED after {result.drafts} drafts in {took:.0f}s")
            show_trace(result, detail=args.reveal)

    quiz = engine.make_questions(notes, args.difficulty, args.batch, progress=progress)
    accepted = quiz.questions
    tally.accepted = len(accepted)
    tally.calls += quiz.plan.calls
    plan = quiz.plan
    print(f"\nIdeas found in the notes: {quiz.topics_found}"
          f" (asked for up to {args.batch} questions)")
    for line in describe_plan(plan, verbose=args.reveal):
        print(f"    plan: {line}")
    if not args.reveal:
        for label, why in plan.dropped:
            print(f"    plan dropped '{label}': {why}")
    if quiz.topics_found < args.batch:
        print("Fewer ideas than questions asked for: that is fine, no idea is repeated to reach the number.")
    for q in quiz.duplicates:
        print(f"    review dropped (same answer as an earlier question): {q.question}")

    print("\n--- generation summary ---")
    print(f"questions made: {len(accepted)} from {tally.requested} idea(s) tried; "
          f"drafts written: {tally.drafts}")
    print(f"model calls: {tally.calls}, total time {time.time() - plan_started:.0f}s")
    if tally.rejections:
        print("drafts rejected, by check:")
        for check, count in tally.rejections.most_common():
            print(f"  {count:3d}  {check}")
    if tally.problems:
        print("model replies that could not be read (first few):")
        for message, count in tally.problems.most_common(3):
            print(f"  {count:3d}  {message}")

    if args.grade and accepted:
        print("\nNow judge each question. Take your time: this is the real test.")
        try:
            for number, q in enumerate(accepted, start=1):
                grade_question(q, number, tally)
                if number <= args.test_grader:
                    check_grader(q, tally)
        except (KeyboardInterrupt, EOFError):
            print("\nStopped early. Reporting what was graded so far.")
    print_report(tally, args.difficulty)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Try the Nagbot quiz on your own notes.")
    parser.add_argument("notes", nargs="?",
                        help="a plain text file (omit to paste)")
    parser.add_argument("--batch", type=int, default=0,
                        help="make N questions and print statistics")
    parser.add_argument("--grade", action="store_true",
                        help="judge each batch question and get a pass/fail report")
    parser.add_argument("--test-grader", type=int, default=0, metavar="N",
                        help="with --grade, also test the answer grader on the first N questions")
    parser.add_argument(
        "--difficulty", choices=list(engine.DIFFICULTIES), default="medium")
    parser.add_argument("--reveal", action="store_true",
                        help="show hidden answers while generating")
    parser.add_argument("--model", help="Ollama model name for this run")
    args = parser.parse_args()
    if args.grade and not args.batch:
        parser.error("--grade needs --batch N")
    if args.model:
        llm.MODEL = args.model

    notes = read_notes(args.notes)
    if len(notes.strip()) < engine.MIN_NOTES_CHARS:
        sys.exit("Those notes are too short to write questions from.")
    try:
        if args.batch:
            run_batch(notes, args)
            return
        asked: list[str] = []
        while quiz_one(notes, args, asked):
            if input("\nAnother question? (y/n) ").strip().lower() != "y":
                break
    except llm.LLMUnavailable as err:
        sys.exit(f"Couldn't use the model '{llm.MODEL}': {err}\n"
                 "Is Ollama running, and is the model pulled? (check with: ollama list)")
    except llm.LLMError as err:
        sys.exit(f"The model replied, but not in a usable form: {err}")
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")


if __name__ == "__main__":
    main()
