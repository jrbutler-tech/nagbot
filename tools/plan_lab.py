"""Look at, and compare, how the notes are planned. Planning only: no questions are written,
so a run takes seconds, not minutes. Nothing leaves your computer.

  python -m tools.plan_lab Sample_files/sample_long.txt                 show the plan
  python -m tools.plan_lab Sample_files/*.txt --compare                 compare the three strategies
  python -m tools.plan_lab Sample_files/*.txt --compare --report docs/experiments/plan-strategy.md
                                                                  ...and write the results for the next session

Strategies: auto (the default: blocks, plus repair above 5,000 characters), blocks (2,500-character blocks), repair (blocks, then a second look at
stretches no idea touched), whole (the earlier way: 6,000-character pieces).
If Sample_files/expected_ideas.json exists, each file's plan is also scored against the
ideas a person listed for it.
"""

import argparse
import json
import sys
import time
from pathlib import Path

from quiz import llm
from quiz import checks as qc
from quiz import engine

EXPECTED = Path(__file__).resolve().parent.parent / "Sample_files" / "expected_ideas.json"


def describe_plan(plan, cleaned: str | None = None, verbose: bool = True) -> list[str]:
    """Plain-text lines that say what was read, what was found, and what was left out."""
    lines = [f"mode: {plan.mode} ({plan.strategy}); {plan.notes_chars} characters; "
             f"{len(plan.blocks)} block(s) read, {plan.calls} planning call(s)",
             f"ideas found: {len(plan.topics)}; covered {plan.covered_share:.0%} of the substantive "
             f"sentences; last sentence used ends at character {plan.last_end}"]
    if plan.salvaged:
        lines.append(f"kept {plan.salvaged} idea(s) from a cut-off reply")
    for start, end, found in plan.repairs:
        lines.append(f"repair: looked again at characters {start}-{end}, found {found} new idea(s)")
    if plan.gaps:
        lines.append("still untouched: " + ", ".join(f"{a}-{b}" for a, b in plan.gaps))
    if plan.usage and plan.usage.get("calls"):
        u = plan.usage
        lines.append(f"tokens: {u['prompt_tokens']} read, {u['output_tokens']} written in {u['calls']} call(s)")
    if verbose:
        for t in plan.topics:
            where = f"{t.start}-{t.end}" if t.start is not None else "?"
            lines.append(f"  [{where}] {t.label}")
        for label, why in plan.dropped:
            lines.append(f"  dropped '{label}': {why}")
        for label, other in plan.similar:
            lines.append(f"  kept both '{label}' and '{other}' (possibly similar)")
        for message in plan.problems:
            lines.append(f"  problem: {message}")
    return lines


def score(plan, expected: list[list[str]]) -> tuple[int, int]:
    """(expected ideas found, expected ideas). An idea counts as found when one topic's
    sentence contains every one of its key words."""
    def tokens(text: str) -> set:
        return {qc._stem(w) for w in qc.normalize(text).split()}   # keeps one-letter symbols like v and u

    found = 0
    for words in expected:
        wanted = {qc._stem(w.lower()) for w in words}
        if any(wanted <= tokens(f"{t.evidence} {t.label}") for t in plan.topics):
            found += 1
    return found, len(expected)


def compare(paths: list[str], repeat: int = 1) -> list[dict]:
    """Run every strategy on every file `repeat` times. The same prompt gives different
    plans from run to run, so one run proves little."""
    expected = json.loads(EXPECTED.read_text()) if EXPECTED.exists() else {}
    rows = []
    for run in range(1, repeat + 1):
        for path in paths:
            name = Path(path).name
            notes = Path(path).read_text(errors="replace")
            for strategy in engine.COMPARED:
                started = time.time()
                plan = engine.plan_topics(notes, strategy=strategy)
                rows.append({"file": name, "strategy": strategy, "run": run, "plan": plan,
                             "seconds": time.time() - started,
                             "score": score(plan, expected[name]) if name in expected else None})
                print(f"  run {run} {name:26s} {strategy:7s} {len(plan.topics):3d} ideas, "
                      f"{plan.covered_share:4.0%} covered, {plan.calls} calls, {rows[-1]['seconds']:.0f}s",
                      flush=True)
    return rows


def _spread(values: list[float], fmt: str = "{:.0f}") -> str:
    """mean (lowest to highest)"""
    if not values:
        return "n/a"
    mean = sum(values) / len(values)
    if len(values) == 1:
        return fmt.format(mean)
    return f"{fmt.format(mean)} ({fmt.format(min(values))}-{fmt.format(max(values))})"


def write_report(rows: list[dict], path: str) -> None:
    runs = max(r["run"] for r in rows)
    out = ["# Planning strategy comparison", "",
           f"Model: {llm.MODEL}. Block {engine.BLOCK_CHARS} characters, whole {engine.WHOLE_CHARS}. "
           f"Planning only; no questions written. {runs} run(s) per cell; each cell shows the mean "
           "and, in brackets, the lowest to highest run.", "",
           "Strategies: `blocks` (default), `repair` (blocks, then a second look at untouched stretches), "
           "`whole` (6,000-character pieces).", "",
           "## Summary", "",
           "| file | chars | strategy | ideas | expected ideas found | covered | calls | seconds | tokens read |",
           "|---|---|---|---|---|---|---|---|---|"]
    keys = list(dict.fromkeys((r["file"], r["strategy"]) for r in rows))
    for file, strategy in keys:
        group = [r for r in rows if r["file"] == file and r["strategy"] == strategy]
        scored = [r["score"][0] / r["score"][1] * 100 for r in group if r["score"]]
        total = next((r["score"][1] for r in group if r["score"]), None)
        found = _spread([r["score"][0] for r in group if r["score"]])
        out.append(f"| {file} | {group[0]['plan'].notes_chars} | {strategy} | "
                   f"{_spread([len(r['plan'].topics) for r in group])} | "
                   f"{found + (f' of {total}' if total else '')} | "
                   f"{_spread([r['plan'].covered_share * 100 for r in group], '{:.0f}')}% | "
                   f"{_spread([r['plan'].calls for r in group])} | {_spread([r['seconds'] for r in group])} | "
                   f"{_spread([(r['plan'].usage or {}).get('prompt_tokens', 0) for r in group])} |")
    out += ["", "## Every run", "",
            "| run | file | strategy | ideas | expected found | covered | calls | cut-off kept | dropped | seconds |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        p = r["plan"]
        got = f"{r['score'][0]}/{r['score'][1]}" if r["score"] else "n/a"
        out.append(f"| {r['run']} | {r['file']} | {r['strategy']} | {len(p.topics)} | {got} | "
                   f"{p.covered_share:.0%} | {p.calls} | {p.salvaged} | {len(p.dropped)} | {r['seconds']:.0f} |")
    out += ["", "## Plans in detail (last run of each)", ""]
    last = {(r["file"], r["strategy"]): r for r in rows}
    for (file, strategy), r in last.items():
        out += [f"### {file} / {strategy}", "", "```"] + describe_plan(r["plan"]) + ["```", ""]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(out) + "\n")
    print(f"\nwrote {path}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Show or compare how notes are planned.")
    parser.add_argument("notes", nargs="+")
    parser.add_argument("--strategy", choices=engine.STRATEGIES, default=engine.STRATEGIES[0])
    parser.add_argument("--compare", action="store_true", help="run every strategy on every file")
    parser.add_argument("--repeat", type=int, default=1, help="with --compare, run everything this many times")
    parser.add_argument("--report", help="with --compare, write the results to this Markdown file")
    parser.add_argument("--model")
    args = parser.parse_args()
    if args.model:
        llm.MODEL = args.model
    try:
        if args.compare:
            rows = compare(args.notes, args.repeat)
            if args.report:
                write_report(rows, args.report)
            return
        for path in args.notes:
            plan = engine.plan_topics(Path(path).read_text(errors="replace"), strategy=args.strategy)
            print(f"\n== {path}")
            print("\n".join(describe_plan(plan)))
    except llm.LLMError as err:
        sys.exit(f"The model could not be used: {err}")


if __name__ == "__main__":
    main()
