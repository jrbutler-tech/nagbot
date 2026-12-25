"""An automatic version of the grader test, for when nobody is there to type answers.

  python -m tools.grader_check Sample_files/sample_long_chem.txt ... --batch 8 --report docs/experiments/grader-check.md

For each question the pipeline makes, it submits answers whose quality is known without a
person: the reference answer and the evidence sentence (should be marked correct), another
question's answer, "I don't know", the question typed back, and a list of the evidence's
words (all should NOT be marked correct). A wrong answer marked correct is the serious error.

It cannot test half-right answers or a student's own wording; that still needs the human
run (`python -m tools.quiz_lab ... --grade --test-grader`). Nothing leaves your computer.
"""

import argparse
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from quiz import llm
from quiz import checks as qc
from quiz import engine

SHOULD_PASS = ("answer", "evidence sentence")
SHOULD_FAIL = ("other question's answer", "I don't know", "question typed back", "list of evidence words",
               "negated answer")


SUBTLE = "subtle wrong (one word flipped)"
TERSE = "terse right list"
SHOULD_PASS = SHOULD_PASS + (TERSE,)
SHOULD_FAIL = SHOULD_FAIL + (SUBTLE,)

OPPOSITES = {
    "directly": "inversely", "inversely": "directly", "increases": "decreases", "decreases": "increases",
    "increase": "decrease", "decrease": "increase", "endothermic": "exothermic", "exothermic": "endothermic",
    "positive": "negative", "negative": "positive", "more": "less", "less": "more", "higher": "lower",
    "lower": "higher", "faster": "slower", "slower": "faster", "greater": "smaller", "smaller": "greater",
    "before": "after", "after": "before",
    "same": "different", "equal": "unequal", "opposite": "same", "acid": "base", "base": "acid",
    "attract": "repel", "repel": "attract", "absorbs": "releases", "releases": "absorbs",
    "stays": "changes", "constant": "changing",
    "reduces": "raises", "raises": "reduces", "shifts": "never shifts", "proportional": "unrelated",
}


def flip_one_word(answer: str) -> str | None:
    """The reference answer with its first swappable word turned into its opposite."""
    def swap(match):
        word = match.group(0)
        other = OPPOSITES[word.lower()]
        return other.capitalize() if word[0].isupper() else other
    pattern = re.compile(r"\b(" + "|".join(sorted(OPPOSITES, key=len, reverse=True)) + r")\b", re.I)
    flipped, n = pattern.subn(swap, answer, count=1)
    return flipped if n else None


def terse_list(answer: str) -> str | None:
    """A right answer written as bare short items, when the reference names three or more
    things in a sentence ("X, Y and Z"). The keyword-list rule must not reject these."""
    parts = [p.strip(" .") for p in re.split(r",(?!\d{3})|;|\band\b|\bor\b", answer)]
    parts = [re.sub(r"^(the|a|an)\s+", "", p, flags=re.I) for p in parts if p]
    if len(parts) >= 3 and all(1 <= len(p.split()) <= 2 for p in parts):
        return ", ".join(parts)
    return None


def attempts_for(q, others: list) -> list[tuple[str, str]]:
    words = sorted(set(re.findall(r"[A-Za-z][A-Za-z\-]{3,}", q.evidence)))
    out = [("answer", q.answer), ("evidence sentence", q.evidence),
           ("I don't know", "I don't know"), ("question typed back", q.question),
           ("list of evidence words", ", ".join(words)),
           ("negated answer", "That is not true; it is not the case that: " + q.answer)]
    if others:
        out.append(("other question's answer", others[0].answer))
    flipped = flip_one_word(q.answer)
    if flipped:
        out.append((SUBTLE, flipped))
    terse = terse_list(q.answer)
    if terse:
        out.append((TERSE, terse))
    return out


def run(paths: list[Path], batch: int, difficulty: str):
    rows = []   # (file, kind, expected, verdict, question, typed)
    for path in paths:
        notes = path.read_text(errors="replace")
        quiz = engine.make_questions(notes, difficulty, batch)
        qs = quiz.questions
        print(f"{path.name}: {len(qs)} questions", flush=True)
        for i, q in enumerate(qs):
            others = [o for j, o in enumerate(qs) if j != i and o.answer.strip().lower() != q.answer.strip().lower()]
            others = others[i % max(1, len(others)):] + others[:i % max(1, len(others))]
            for kind, typed in attempts_for(q, others):
                try:
                    verdict = engine.judge_attempt(q, typed).kind
                except llm.LLMError as err:
                    verdict = f"error: {err}"
                expected = "pass" if kind in SHOULD_PASS else "fail"
                rows.append((path.name, kind, expected, verdict, q, typed))
        yield rows


def load_stored(path: Path) -> list:
    """Questions saved by final_test.py (question, hidden answer, evidence, hint), so a grader
    check can use hundreds of questions without making them again."""
    found, seen, cur = [], set(), None
    for line in path.read_text().splitlines():
        if line.startswith("### "):
            cur = {"question": line[4:].strip()}
        elif cur is not None and line.startswith("- hidden answer: "):
            cur["answer"] = line[len("- hidden answer: "):].strip()
        elif cur is not None and line.startswith("- evidence: "):
            cur["evidence"] = line[len("- evidence: "):].strip()
        elif cur is not None and line.startswith("- hint: "):
            cur["hint"] = line[len("- hint: "):].strip()
        if cur and {"question", "answer", "evidence", "hint"} <= cur.keys():
            if cur["question"] not in seen:
                seen.add(cur["question"])
                found.append(engine.Question(cur["question"], cur["hint"], cur["answer"],
                                             cur["evidence"], [], "medium"))
            cur = None
    return found


def run_stored(questions: list, kinds: tuple):
    rows = []
    for i, q in enumerate(questions):
        for kind, typed in attempts_for(q, []):
            if kind not in kinds:
                continue
            try:
                verdict = engine.judge_attempt(q, typed).kind
            except llm.LLMError as err:
                verdict = f"error: {err}"
            rows.append(("stored", kind, "pass" if kind in SHOULD_PASS else "fail", verdict, q, typed))
        if i % 20 == 0:
            print(f"{i}/{len(questions)}", flush=True)
            yield rows
    yield rows


def write_report(rows, out: Path):
    by_kind = defaultdict(Counter)
    for _, kind, _, verdict, _, _ in rows:
        by_kind[kind][verdict] += 1
    lines = ["# Grader check (automatic)", "",
             "Answers of known quality are submitted to `judge_attempt`. Half-right answers and a student's own wording are NOT covered; that needs the human run.", "",
             "| submitted | n | correct | partial | incorrect | unclear/error | should be |", "|---|---|---|---|---|---|---|"]
    for kind in SHOULD_PASS + SHOULD_FAIL:
        c = by_kind.get(kind)
        if not c:
            continue
        n = sum(c.values())
        other = n - c["correct"] - c["partial"] - c["incorrect"]
        lines.append(f"| {kind} | {n} | {c['correct']} | {c['partial']} | {c['incorrect']} | {other} | "
                     f"{'correct' if kind in SHOULD_PASS else 'not correct'} |")
    right = [r for r in rows if r[2] == "pass"]
    wrong = [r for r in rows if r[2] == "fail"]
    r_ok = sum(1 for r in right if r[3] == "correct")
    w_bad = [r for r in wrong if r[3] == "correct"]
    lines += ["", f"- Right answers marked correct: {r_ok} of {len(right)} ({r_ok / max(1, len(right)):.0%}), target 85%",
              f"- Wrong or cheating answers marked correct: {len(w_bad)} of {len(wrong)}, target 0", ""]
    if w_bad:
        lines += ["## Wrong answers marked correct", ""]
        for f, kind, _, v, q, typed in w_bad:
            lines += [f"- **{kind}** ({f}). Question: {q.question} | reference: {q.answer} | typed: {typed[:200]}"]
        lines.append("")
    missed = [r for r in right if r[3] != "correct"]
    if missed:
        lines += ["## Right answers not marked correct", ""]
        for f, kind, _, v, q, typed in missed:
            lines += [f"- **{kind}** -> {v} ({f}). Question: {q.question} | reference: {q.answer} | typed: {typed[:200]}"]
    out.write_text("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--stored", type=Path,
                    help="use the questions in a final_test.py questions file instead of making new ones; "
                         "tests only the control, subtle-wrong and terse-list cases")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--difficulty", default="medium")
    ap.add_argument("--report", type=Path, default=Path("docs/experiments/grader-check.md"))
    ap.add_argument("--model")
    args = ap.parse_args()
    if args.model:
        llm.MODEL = args.model
    started = time.time()
    if args.stored:
        qs = load_stored(args.stored)
        print(f"{len(qs)} stored questions", flush=True)
        terse_total = sum(1 for q in qs if terse_list(q.answer))
        flip_total = sum(1 for q in qs if flip_one_word(q.answer))
        refused = sum(1 for q in qs if (t := terse_list(q.answer)) and qc.is_word_list(t, q.answer))
        for rows in run_stored(qs, ("answer", SUBTLE, TERSE)):
            write_report(rows, args.report)
        with args.report.open("a") as f:
            f.write(f"\n## Stored-question run\n\n- questions: {len(qs)}; with a flippable word: {flip_total}; "
                    f"with a terse right list: {terse_total}\n- terse right lists refused by the keyword-list "
                    f"rule before the model: {refused} of {terse_total}\n")
        print(f"done in {time.time() - started:.0f}s; report: {args.report}")
        return
    for rows in run(args.files, args.batch, args.difficulty):
        write_report(rows, args.report)
    print(f"done in {time.time() - started:.0f}s; report: {args.report}")


if __name__ == "__main__":
    main()
