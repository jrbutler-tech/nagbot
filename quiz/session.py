"""A quiz a student can pause and come back to (roadmap item 2a). Plain code, no screen.

A quiz is built from one set of notes. The planner lists the ideas; questions are made in
parts of exactly PART_SIZE, one question per idea, spread across the notes. A part is only
built when it is asked for, so the first part is ready quickly and later parts can be built in
the background. If an idea cannot be turned into a question, the next unused idea takes its
place until the part is full or the ideas run out. A failed idea is never shown as a failed
answer: it is "no_question", and the student is never marked down for it.

Every idea keeps one record (label, source sentence, status, attempts, outcome, hints), and
the whole quiz is saved after every answer, so it can be resumed after a restart in the same
place. The reference answer and source sentence stay inside the record until a question is
finished; `public_view` is the only thing meant for a page.

  quiz = start_quiz(notes, task_id=3)            # plans the ideas (one model session)
  build_next_part(quiz, store=store)             # makes the first 5 questions
  public_view(quiz)                              # what to show now
  submit(quiz, "my answer", store=store)         # grade one attempt, move on when finished
"""

import json
import os
import tempfile
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from quiz import checks as qc
from quiz import engine

PART_SIZE = 5
MAX_ATTEMPTS = 3
RETRY_LIMIT = 2                  # question-making tries per idea across quizzes, then it is let go
EXPIRY_DAYS = 7                  # days after the last activity (the length is still to be decided, 2d)
DATA_FILE = Path("~/.nagbot/quizzes.json").expanduser()

NOT_ASKED = "not_asked"          # no question made yet (not in a built part)
ASKED = "asked"                  # has a question, in a built part
NO_QUESTION = "no_question"      # every draft was rejected, or its answer repeated another
CORRECT = "correct"
WRONG_AFTER_3 = "wrong_after_3"


@dataclass
class Idea:
    label: str
    evidence: str                 # the checked sentence from the notes
    context: str                  # the part of the notes the model reads for this idea
    status: str = NOT_ASKED
    tries: int = 0                # times question creation was attempted for it
    question: dict | None = None  # the full Question, hidden answer included
    part: int | None = None       # index of the part it was placed in
    attempts: int = 0
    outcome: str = ""             # "", CORRECT or WRONG_AFTER_3
    hints: list = field(default_factory=list)


@dataclass
class Quiz:
    id: int
    task_id: int | None
    difficulty: str
    created: str
    ideas: list
    order: list                   # idea indexes, spread evenly across the notes
    parts: list = field(default_factory=list)   # per built part: idea indexes, in note order
    part_no: int = 0              # where the student is
    slot: int = 0
    title: str = ""               # the task it came from, for the Quizzes list
    phase: str = "ready"          # planning, building (first part), ready or failed
    note: str = ""                # why a quiz failed, in words for the student
    updated: str = ""             # last activity, set on every save

    @property
    def parts_total(self) -> int:
        """How many parts the notes support. Leftover ideas (fewer than a part) stay not tested,
        except that notes with 1 to 4 ideas give one short part. Built parts never exceed it."""
        if not self.ideas:
            return 0
        return max(len(self.parts), len(self.ideas) // PART_SIZE, 1)


# ---------------- making a quiz ----------------
def start_quiz(notes: str, task_id: int | None = None, difficulty: str = "medium",
               llm=None, store=None) -> Quiz:
    """Plan the ideas. No questions are made yet. Raises llm.LLMError if the model is unreachable."""
    plan = engine.plan_topics(notes, llm)
    ideas = [Idea(t.label, t.evidence, t.context) for t in plan.topics]
    quiz = Quiz(store.next_id() if store else 1, task_id, difficulty,
                datetime.now().isoformat(timespec="seconds"), ideas, engine.spread_order(len(ideas)))
    if store:
        store.save(quiz)
    return quiz


def expires(quiz: Quiz) -> str:
    """When the quiz goes, as an ISO time: EXPIRY_DAYS after its last activity."""
    last = datetime.fromisoformat(quiz.updated or quiz.created)
    return (last + timedelta(days=EXPIRY_DAYS)).isoformat(timespec="seconds")


def seed_from(quiz: Quiz, kinds=("not_tested",), title: str | None = None, store=None) -> Quiz | None:
    """A new quiz from some of this quiz's topics, with fresh questions: the not-tested ideas
    (the next quiz), and/or the failed and shaky ones (a reattempt). An idea no question could be
    made for is retried until it has had RETRY_LIMIT tries, then it is let go. None if nothing is left."""
    from quiz import summary as summ    # imported here: quiz.summary imports this module
    chosen = []
    for idea in quiz.ideas:
        kind = summ._kind(idea)
        if kind not in kinds:
            continue
        if idea.status == NO_QUESTION and idea.tries >= RETRY_LIMIT:
            continue
        chosen.append(Idea(idea.label, idea.evidence, idea.context,
                           tries=idea.tries if idea.status == NO_QUESTION else 0))
    if not chosen:
        return None
    now = datetime.now().isoformat(timespec="seconds")
    seeded = Quiz(store.next_id() if store else 1, quiz.task_id, quiz.difficulty, now, chosen,
                  engine.spread_order(len(chosen)), title=title or quiz.title, phase="building", updated=now)
    if store:
        store.save(seeded)
    return seeded


def _topic(idea: Idea) -> engine.Topic:
    return engine.Topic(idea.label, idea.evidence, idea.context)


def _asked_questions(quiz: Quiz) -> list:
    return [engine.Question(**i.question) for i in quiz.ideas if i.question]


def build_next_part(quiz: Quiz, llm=None, store=None) -> list | None:
    """Make the next part of questions. Returns the idea indexes in it, or None when there is
    nothing left to build (every part is built, or no idea can still make a question).
    A part is short only when the ideas run out. Raises llm.LLMError if the model is unreachable;
    ideas not yet tried are left untouched, so the build can simply be run again."""
    if len(quiz.parts) >= quiz.parts_total and quiz.parts:
        return None
    chosen: list[int] = []
    try:
        for index in quiz.order:
            idea = quiz.ideas[index]
            if idea.status != NOT_ASKED:
                continue
            if len(chosen) >= PART_SIZE:
                break
            made = engine.create_question(
                "", quiz.difficulty, avoid=[q.question for q in _asked_questions(quiz)],
                llm=llm, topic=_topic(idea))
            idea.tries += 1
            q = made.question
            if q is None or any(qc.same_answer(q.answer, other.answer) for other in _asked_questions(quiz)):
                idea.status = NO_QUESTION      # the next unused idea takes its place
                continue
            idea.status, idea.question, idea.part = ASKED, asdict(q), len(quiz.parts)
            chosen.append(index)
    finally:
        # keep what was made even if the model dropped out part way
        if chosen:
            quiz.parts.append(sorted(chosen))
            if store:
                store.save(quiz)
    return sorted(chosen) or None


# ---------------- where the student is ----------------
def state(quiz: Quiz) -> str:
    """ready: a question is waiting. needs_build: the next part has not been made.
    done: nothing is left to ask."""
    if quiz.part_no < len(quiz.parts):
        return "ready"
    can_build = any(i.status == NOT_ASKED for i in quiz.ideas) and len(quiz.parts) < quiz.parts_total
    return "needs_build" if can_build else "done"


def _current_idea(quiz: Quiz) -> Idea | None:
    if quiz.part_no >= len(quiz.parts):
        return None
    return quiz.ideas[quiz.parts[quiz.part_no][quiz.slot]]


def public_view(quiz: Quiz) -> dict:
    """The only view of a quiz meant for a page: no answer and no source sentence."""
    idea = _current_idea(quiz)
    view = {"quiz_id": quiz.id, "task_id": quiz.task_id, "title": quiz.title, "phase": quiz.phase,
            "note": quiz.note, "state": state(quiz),
            "part": min(quiz.part_no + 1, max(len(quiz.parts), 1)), "parts_total": quiz.parts_total}
    if idea:
        view.update({
            "number": quiz.slot + 1, "of": len(quiz.parts[quiz.part_no]),
            "question": engine.Question(**idea.question).public()["question"],
            "attempts_used": idea.attempts, "attempts_left": MAX_ATTEMPTS - idea.attempts,
            "hints": list(idea.hints)})
    return view


def submit(quiz: Quiz, text: str, llm=None, store=None) -> dict:
    """Grade one attempt at the current question. The student has MAX_ATTEMPTS. When the
    question is finished (right, or wrong a third time) the quiz moves on, and the source
    sentence is shown. An unreadable grade ("unclear") costs no attempt. The quiz is saved
    before returning."""
    idea = _current_idea(quiz)
    if idea is None:
        return {"verdict": "none", "finished": False, "quiz_state": state(quiz)}
    q = engine.Question(**idea.question)
    verdict = engine.judge_attempt(q, text, llm)
    if verdict.kind == "unclear":
        return {"verdict": "unclear", "finished": False, "attempts_left": MAX_ATTEMPTS - idea.attempts}
    idea.attempts += 1
    result = {"verdict": verdict.kind, "finished": False,
              "attempts_left": MAX_ATTEMPTS - idea.attempts}
    if verdict.kind == "correct":
        idea.outcome = CORRECT
    elif idea.attempts >= MAX_ATTEMPTS:
        idea.outcome = WRONG_AFTER_3
    else:
        hint = engine.next_hint(q, idea.attempts, text, list(idea.hints), verdict.missing, llm)
        idea.hints.append(hint)
        result["hint"] = hint
    if idea.outcome:
        result.update(finished=True, label=idea.label, source=idea.evidence)
        quiz.slot += 1
        if quiz.slot >= len(quiz.parts[quiz.part_no]):
            quiz.part_no, quiz.slot = quiz.part_no + 1, 0
            result["part_complete"] = True
            result["part_done"] = quiz.part_no          # 1-based number of the part just finished
    result["quiz_state"] = state(quiz)       # not "state": the dashboard reply already has one
    if store:
        store.save(quiz)
    return result


# ---------------- saving ----------------
def _quiz_from_dict(raw: dict) -> Quiz:
    ideas = [Idea(**i) for i in raw["ideas"]]
    return Quiz(**{**raw, "ideas": ideas})


class QuizStore:
    """All quizzes in one JSON file, written whole and swapped in, so a crash cannot leave half a file."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = Path(path)
        self.quizzes: dict[int, Quiz] = {}
        self.lock = threading.RLock()    # a background build and an answer may save at the same time
        if self.path.exists():
            for raw in json.loads(self.path.read_text()).get("quizzes", []):
                quiz = _quiz_from_dict(raw)
                self.quizzes[quiz.id] = quiz

    def next_id(self) -> int:
        with self.lock:
            return max(self.quizzes, default=0) + 1

    def get(self, quiz_id: int) -> Quiz | None:
        return self.quizzes.get(quiz_id)

    def list(self) -> list:
        return list(self.quizzes.values())

    def save(self, quiz: Quiz) -> None:
        with self.lock:
            quiz.updated = datetime.now().isoformat(timespec="seconds")
            self.quizzes[quiz.id] = quiz
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.path.parent)
            with os.fdopen(fd, "w") as f:
                json.dump({"quizzes": [asdict(q) for q in self.quizzes.values()]}, f, indent=2)
            os.replace(tmp, self.path)
