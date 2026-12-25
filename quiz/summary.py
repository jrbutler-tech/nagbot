"""The summary after a part of a quiz, and the review list (roadmap item 2b). Plain code, no screen.

Four groups, from what the student actually did (see docs/quiz-summary-design.md):

  passed      correct on attempt 1 or 2
  shaky       correct, but only on attempt 3: "May need a little more review"
  failed      still wrong after 3 attempts
  not tested  anything not asked or not answered yet, including ideas no question could be
              made for. The student is never marked wrong for these.

"Failed" only ever means the student got the answer wrong three times.

Secrecy: a source sentence usually contains the answer. So a source is shown only for a question
the student has finished. A not-tested idea may still be asked later, so it shows its label only,
until the quiz is over (`final=True`). The reference answer itself is never in a summary.
"""

from quiz import session as qs

SHAKY_NOTICE = "May need a little more review"
LAST_ATTEMPT = qs.MAX_ATTEMPTS

REASONS = {
    "not_reached": "Not asked in this quiz yet",
    "unanswered": "Not answered yet",
    "no_question": "No good question could be made for this idea",
}


def part_finished(quiz: qs.Quiz, part: int) -> bool:
    return 0 <= part < len(quiz.parts) and all(
        quiz.ideas[i].outcome for i in quiz.parts[part])


def _entry(idea: qs.Idea, kind: str, with_source: bool) -> dict:
    entry = {"label": idea.label, "kind": kind}
    if kind in ("passed", "shaky", "failed"):
        entry["attempts"] = idea.attempts
    if kind == "shaky":
        entry["notice"] = SHAKY_NOTICE
    if with_source:
        entry["source"] = idea.evidence
    return entry


def _kind(idea: qs.Idea) -> str:
    if idea.outcome == qs.WRONG_AFTER_3:
        return "failed"
    if idea.outcome == qs.CORRECT:
        return "shaky" if idea.attempts >= LAST_ATTEMPT else "passed"
    return "not_tested"


def _not_tested(idea: qs.Idea, final: bool) -> dict:
    reason = ("no_question" if idea.status == qs.NO_QUESTION
              else "unanswered" if idea.status == qs.ASKED else "not_reached")
    return {**_entry(idea, "not_tested", final), "reason": REASONS[reason]}


def _groups(quiz: qs.Quiz, scope: list, final: bool) -> dict:
    """Answered ideas in `scope` by kind. Not tested always covers the whole quiz."""
    groups = {"passed": [], "shaky": [], "failed": [], "not_tested": []}
    for index in scope:
        idea = quiz.ideas[index]
        if _kind(idea) != "not_tested":
            groups[_kind(idea)].append(_entry(idea, _kind(idea), True))
    groups["not_tested"] = [_not_tested(i, final) for i in quiz.ideas if _kind(i) == "not_tested"]
    return groups


def summarize(quiz: qs.Quiz, part: int | None = None, final: bool = False) -> dict:
    """The summary of one part (0-based), or of everything answered so far when `part` is None.
    `final=True` (the quiz is over or expiring) lets not-tested ideas show their source sentence."""
    if part is None:
        scope = [i for built in quiz.parts for i in built]
    else:
        scope = quiz.parts[part] if 0 <= part < len(quiz.parts) else []
    groups = _groups(quiz, scope, final)
    return {
        "quiz_id": quiz.id,
        "part": None if part is None else part + 1,
        "parts_total": quiz.parts_total,
        "part_finished": None if part is None else part_finished(quiz, part),
        **groups,
        "counts": {name: len(items) for name, items in groups.items()},
        "review": review_list(quiz, final),
    }


def review_list(quiz: qs.Quiz, final: bool = False) -> list:
    """Topics to go back over, across every part answered so far: failed first, then shaky
    (marked "May need a little more review"), then not tested. Each group keeps the order of the notes."""
    everything = _groups(quiz, [i for built in quiz.parts for i in built], final)
    return everything["failed"] + everything["shaky"] + everything["not_tested"]
