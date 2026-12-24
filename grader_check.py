"""An automatic version of the grader test, for when nobody is there to type answers.

  python grader_check.py Sample_files/sample_long_chem.txt ... --batch 8 --report docs/experiments/grader-check.md

For each question the pipeline makes, it submits answers whose quality is known without a
person: the reference answer and the evidence sentence (should be marked correct), another
question's answer, "I don't know", the question typed back, and a list of the evidence's
words (all should NOT be marked correct). A wrong answer marked correct is the serious error.

It cannot test half-right answers or a student's own wording; that still needs the human
run (`quiz_lab.py --grade --test-grader`). Nothing leaves your computer.
"""

import argparse
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import llm
import quiz_engine as engine

SHOULD_PASS = ("answer", "evidence sentence")
SHOULD_FAIL = ("other question's answer", "I don't know", "question typed back", "list of evidence words")


def attempts_for(q, others: list) -> list[tuple[str, str]]:
    words = sorted(set(re.findall(r"[A-Za-z][A-Za-z\-]{3,}", q.evidence)))
    out = [("answer", q.answer), ("evidence sentence", q.evidence),
           ("I don't know", "I don't know"), ("question typed back", q.question),
           ("list of evidence words", ", ".join(words))]
    if others:
        out.append(("other question's answer", others[0].answer))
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
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--difficulty", default="medium")
    ap.add_argument("--report", type=Path, default=Path("docs/experiments/grader-check.md"))
    ap.add_argument("--model")
    args = ap.parse_args()
    if args.model:
        llm.MODEL = args.model
    started = time.time()
    for rows in run(args.files, args.batch, args.difficulty):
        write_report(rows, args.report)
    print(f"done in {time.time() - started:.0f}s; report: {args.report}")


if __name__ == "__main__":
    main()
