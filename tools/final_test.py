"""The final test: make questions from many long notes, several times each, and report how
many ideas turned into a question that passed every check.

  python -m tools.final_test Sample_files/sample_long*.txt --runs 2 --batch 10 \\
      --report docs/experiments/final-test.md --questions docs/experiments/final-test-questions.md

Success rate = questions that passed every check / ideas tried. An idea whose drafts all fail
is simply not shown, so this is the share of attempts that reach a student. The target is 85%.
A pass here means the checks accepted the question, not that a person would. That is why every
passing question is written to the --questions file with its answer, evidence and the fact
checker's reason, ready to be read and marked.

The report is rewritten after every run, so a long test can be stopped without losing results.
Nothing leaves your computer.
"""

import argparse
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

from quiz import llm
from quiz import engine

TARGET = 0.85


def run_one(path: Path, batch: int, difficulty: str) -> dict:
    notes = path.read_text(errors="replace")
    started = time.time()
    quiz = engine.make_questions(notes, difficulty, batch)
    rejected = Counter(r.check for _, res in quiz.results for r in res.rejections)
    attempted = len(quiz.results)
    return {"file": path.name, "chars": quiz.plan.notes_chars, "quiz": quiz, "attempted": attempted,
            "delivered": len(quiz.questions), "ideas": quiz.topics_found, "rejected": rejected,
            "seconds": time.time() - started, "strategy": quiz.plan.strategy,
            "calls": quiz.plan.calls + sum(res.calls for _, res in quiz.results)}


def rate(rows: list[dict]) -> float | None:
    attempted = sum(r["attempted"] for r in rows)
    return sum(r["delivered"] for r in rows) / attempted if attempted else None


def summary_lines(rows: list[dict], batch: int) -> list[str]:
    out = []
    overall = rate(rows)
    if overall is None:
        return ["No ideas were attempted."]
    verdict = "PASS" if overall >= TARGET else "FAIL"
    out.append(f"{verdict}: {sum(r['delivered'] for r in rows)} of {sum(r['attempted'] for r in rows)} "
               f"ideas tried became a question that passed every check ({overall:.0%}), target {TARGET:.0%}")
    runs = {}
    for r in rows:
        runs.setdefault(r["run"], []).append(r)
    per_run = [rate(g) for g in runs.values() if rate(g) is not None]
    if len(per_run) > 1:
        out.append(f"by run: {', '.join(f'{x:.0%}' for x in per_run)}")
    files = {}
    for r in rows:
        files.setdefault(r["file"], []).append(r)
    low = [(f, rate(g)) for f, g in files.items() if rate(g) is not None and rate(g) < TARGET]
    out.append(f"files at or above {TARGET:.0%}: {len(files) - len(low)} of {len(files)}"
               + (f"; below: {', '.join(f'{f} ({x:.0%})' for f, x in low)}" if low else ""))
    asked = sum(batch for _ in rows)
    out.append(f"questions delivered against the {batch} asked for per run: "
               f"{sum(r['delivered'] for r in rows)} of {asked} "
               f"(fewer is expected when the notes teach fewer ideas than that)")
    out.append(f"median seconds per run: {statistics.median(r['seconds'] for r in rows):.0f}")
    return out


def write_report(rows: list[dict], batch: int, path: str) -> None:
    out = ["# Final test: long notes", "",
           f"Model: {llm.MODEL}. Up to {batch} questions per run, difficulty as set per run. "
           "Success rate = questions passing every check / ideas tried. A passing question has not "
           "been judged by a person; see the questions file for that.", "", "## Result", ""]
    out += [f"- {line}" for line in summary_lines(rows, batch)]
    out += ["", "## By file", "",
            "| file | chars | runs | ideas found | tried | delivered | pass rate | seconds (mean) | calls (mean) |",
            "|---|---|---|---|---|---|---|---|---|"]
    files = {}
    for r in rows:
        files.setdefault(r["file"], []).append(r)
    for file, group in files.items():
        out.append(f"| {file} | {group[0]['chars']} | {len(group)} | "
                   f"{statistics.mean(r['ideas'] for r in group):.0f} | {sum(r['attempted'] for r in group)} | "
                   f"{sum(r['delivered'] for r in group)} | "
                   f"{(rate(group) or 0):.0%} | {statistics.mean(r['seconds'] for r in group):.0f} | "
                   f"{statistics.mean(r['calls'] for r in group):.0f} |")
    totals = Counter()
    for r in rows:
        totals.update(r["rejected"])
    out += ["", "## Why drafts were rejected (all runs)", "", "| check | drafts |", "|---|---|"]
    out += [f"| {check} | {count} |" for check, count in totals.most_common()]
    out += ["", "## Every run", "",
            "| run | file | strategy | ideas | tried | delivered | rate | dropped as duplicate | seconds |",
            "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        share = r["delivered"] / r["attempted"] if r["attempted"] else 0
        out.append(f"| {r['run']} | {r['file']} | {r['strategy']} | {r['ideas']} | {r['attempted']} | "
                   f"{r['delivered']} | {share:.0%} | {len(r['quiz'].duplicates)} | {r['seconds']:.0f} |")
    _write(path, out)


def write_questions(rows: list[dict], path: str) -> None:
    out = ["# Questions from the final test, for a person to judge", "",
           "Each passing question is shown with its hidden answer, the evidence it was written from, "
           "and the fact checker's one-sentence reason. Mark each one:", "",
           "- **Leak**: could someone who never studied answer it from the wording alone?",
           "- **Right**: does the evidence really support the answer?",
           "- **Clear**: would a classmate who knew the material give one clear answer?", ""]
    for r in rows:
        out += [f"## {r['file']} (run {r['run']})", ""]
        for topic, result in r["quiz"].results:
            q = result.question
            if not q:
                reasons = "; ".join(f"{x.check}: {x.reason}" for x in result.rejections[-2:])
                out += [f"- _not shown_: idea '{topic.label}' failed every draft ({reasons})", ""]
                continue
            said = next((s for _, ok, s in reversed(result.evaluations) if ok), "")
            out += [f"### {q.question}", "",
                    f"- idea: {topic.label}", f"- hidden answer: {q.answer}", f"- hint: {q.hint}",
                    f"- evidence: {q.evidence}", f"- fact checker: {said or '(no reason)'}",
                    "- judged: leak [ ]  right [ ]  clear [ ]", ""]
    _write(path, out)


def _write(path: str, lines: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Final test of question making on long notes.")
    parser.add_argument("notes", nargs="+")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--batch", type=int, default=10)
    parser.add_argument("--difficulty", choices=list(engine.DIFFICULTIES), default="medium")
    parser.add_argument("--report", default="docs/experiments/final-test.md")
    parser.add_argument("--questions", default="docs/experiments/final-test-questions.md")
    parser.add_argument("--model")
    args = parser.parse_args()
    if args.model:
        llm.MODEL = args.model
    rows: list[dict] = []
    try:
        for run in range(1, args.runs + 1):
            for name in args.notes:
                row = run_one(Path(name), args.batch, args.difficulty)
                row["run"] = run
                rows.append(row)
                share = row["delivered"] / row["attempted"] if row["attempted"] else 0
                print(f"run {run} {row['file']:30s} {row['ideas']:3d} ideas, "
                      f"{row['delivered']}/{row['attempted']} passed ({share:.0%}), {row['seconds']:.0f}s",
                      flush=True)
                write_report(rows, args.batch, args.report)
                write_questions(rows, args.questions)
    except llm.LLMError as err:
        print(f"Stopped: the model could not be used: {err}")
    except KeyboardInterrupt:
        print("Stopped early; reporting what was finished.")
    if rows:
        print()
        print("\n".join(summary_lines(rows, args.batch)))
        print(f"\nwrote {args.report} and {args.questions}")


if __name__ == "__main__":
    main()
