"""Runs quizzes for the dashboard (roadmap item 2c): starting one from pasted notes, building the
parts in the background, answering, listing, and following up. No web code here; `nagbot/app.py`
wires this in and `nagbot/dashboard.py` exposes it.

Planning the ideas and building each part take minutes with the local model, so they run on a
background thread while the quiz shows "preparing". The student can answer part 1 while part 2 is
made: one part is always built ahead of where they are, never more, so the model is not busy
making questions nobody has reached.

Nothing returned from here holds a reference answer or a source sentence of an unfinished question.
"""

import threading
from datetime import datetime

from quiz import llm as llm_module
from quiz import engine
from quiz import session as qs
from quiz import summary as summ

MIN_NOTES_CHARS = 200
MAX_NOTES_CHARS = 60_000
FOLLOW_UP_KINDS = ("failed", "shaky", "not_tested")


class QuizError(ValueError):
    """Something the student should be told, in plain words."""


class QuizManager:
    def __init__(self, store: qs.QuizStore | None = None, llm=None, background: bool = True):
        self.store = store or qs.QuizStore()
        self.llm = llm                   # None = the real local model
        self.background = background     # tests run the work inline
        self.lock = threading.RLock()
        self._building: set[int] = set()
        self._threads: list[threading.Thread] = []

    # ---- starting ----
    def start(self, task_id: int | None, title: str, notes: str) -> int:
        notes = (notes or "").strip()
        if len(notes) < MIN_NOTES_CHARS:
            raise QuizError("Paste a bit more of your notes (at least a few sentences) to make questions.")
        if len(notes) > MAX_NOTES_CHARS:
            raise QuizError(f"That is a lot of text. Paste up to {MAX_NOTES_CHARS:,} characters at a time.")
        with self.lock:
            quiz = qs.Quiz(self.store.next_id(), task_id, "medium",
                           datetime.now().isoformat(timespec="seconds"), [], [],
                           title=title, phase="planning")
            self.store.save(quiz)
        self._run(self._plan_and_build, quiz, notes)
        return quiz.id

    def _plan_and_build(self, quiz: qs.Quiz, notes: str) -> None:
        try:
            planned = qs.start_quiz(notes, quiz.task_id, quiz.difficulty, llm=self.llm)
            if not planned.ideas:
                return self._fail(quiz, "I couldn't find separate ideas to ask about in those notes.")
            quiz.ideas, quiz.order, quiz.phase = planned.ideas, planned.order, "building"
            self.store.save(quiz)
            self._build(quiz)
        except llm_module.LLMError as err:
            self._fail(quiz, f"The local model isn't available ({err}). Check that Ollama is running.")

    def _build(self, quiz: qs.Quiz) -> None:
        """Build the next part. The first one moves the quiz from building to ready."""
        try:
            made = qs.build_next_part(quiz, llm=self.llm, store=self.store)
        except llm_module.LLMError as err:
            if not quiz.parts:
                return self._fail(quiz, f"The local model isn't available ({err}). Check that Ollama is running.")
            return                       # later parts can be built again on the next request
        finally:
            with self.lock:
                self._building.discard(quiz.id)
        if not quiz.parts:
            return self._fail(quiz, "I couldn't make a good question from those notes. "
                                    "Try pasting more, or clearer, notes.")
        if quiz.phase != "ready":
            quiz.phase = "ready"
            self.store.save(quiz)

    def _fail(self, quiz: qs.Quiz, note: str) -> None:
        quiz.phase, quiz.note = "failed", note
        self.store.save(quiz)

    def _run(self, work, *args) -> None:
        if not self.background:
            return work(*args)
        thread = threading.Thread(target=work, args=args, daemon=True)
        self._threads.append(thread)
        thread.start()

    def wait(self) -> None:
        """Wait for background work (used by tests and on shutdown)."""
        for thread in list(self._threads):
            thread.join()

    def ensure_ahead(self, quiz: qs.Quiz) -> None:
        """Keep one part built ahead of the student, and no more."""
        with self.lock:
            if (quiz.id in self._building or quiz.phase != "ready"
                    or len(quiz.parts) - quiz.part_no >= 2
                    or not any(i.status == qs.NOT_ASKED for i in quiz.ideas)
                    or len(quiz.parts) >= quiz.parts_total):
                return
            self._building.add(quiz.id)
        self._run(self._build, quiz)

    # ---- playing ----
    def _get(self, quiz_id: int) -> qs.Quiz:
        quiz = self.store.get(quiz_id)
        if quiz is None:
            raise QuizError("I can't find that quiz. It may have expired.")
        return quiz

    def view(self, quiz_id: int) -> dict:
        quiz = self._get(quiz_id)
        self.ensure_ahead(quiz)
        view = qs.public_view(quiz)
        view["preparing_next"] = quiz.id in self._building
        return view

    def answer(self, quiz_id: int, text: str) -> dict:
        quiz = self._get(quiz_id)
        if quiz.phase != "ready":
            raise QuizError("This quiz isn't ready yet.")
        if len(text or "") > 2000:
            raise QuizError("Keep the answer under 2,000 characters.")
        if qs.state(quiz) != "ready":
            raise QuizError("There's no question waiting. Open the quiz to see where you are.")
        result = qs.submit(quiz, text or "", llm=self.llm, store=self.store)
        self.ensure_ahead(quiz)
        return result

    def summary(self, quiz_id: int, part: int | None = None) -> dict:
        # Not-tested topics never show their source sentence on screen: they seed the next quiz,
        # and the sentence would give the answer away. Only the expiry document (2d) shows them.
        quiz = self._get(quiz_id)
        return {**summ.summarize(quiz, None if part is None else part - 1), "title": quiz.title}

    # ---- lists ----
    def listing(self) -> list:
        """Every open quiz, newest first, as the Quizzes section shows them."""
        rows = []
        for quiz in sorted(self.store.list(), key=lambda q: q.created, reverse=True):
            done_state = qs.state(quiz) == "done" and quiz.phase == "ready"
            if quiz.phase in ("planning", "building"):
                status = "Preparing questions"
            elif quiz.phase == "failed":
                status = "Couldn't make questions"
            elif done_state:
                status = "Done"
            elif quiz.part_no == 0 and quiz.slot == 0 and not any(i.attempts for i in quiz.ideas):
                status = "Not started"
            else:
                status = f"Part {min(quiz.part_no + 1, quiz.parts_total)} of {quiz.parts_total}"
            asked = [i for i in quiz.ideas if i.status == qs.ASKED]
            rows.append({
                "id": quiz.id, "title": quiz.title, "task_id": quiz.task_id, "phase": quiz.phase,
                "status": status, "note": quiz.note, "expires": qs.expires(quiz),
                "answered": sum(1 for i in asked if i.outcome), "questions": len(asked),
                "state": qs.state(quiz) if quiz.phase == "ready" else quiz.phase,
            })
        return rows

    def review(self) -> list:
        """Topics to go back over across all quizzes: failed, then shaky, then not tested."""
        order = {"failed": 0, "shaky": 1, "not_tested": 2}
        topics = []
        for quiz in self.store.list():
            if quiz.phase != "ready" or not any(i.outcome for i in quiz.ideas):
                continue                     # nothing answered yet, so nothing to review
            for entry in summ.review_list(quiz):
                topics.append({**entry, "quiz_id": quiz.id, "quiz_title": quiz.title})
        return sorted(topics, key=lambda t: order[t["kind"]])

    # ---- following up ----
    def follow_up(self, quiz_id: int, kinds=("not_tested",)) -> int:
        """Start a new quiz, with fresh questions, from this quiz's not-tested topics (the next quiz),
        or from its failed and shaky topics (a reattempt)."""
        kinds = tuple(kinds)
        if not kinds or any(k not in FOLLOW_UP_KINDS for k in kinds):
            raise QuizError("Pick failed, shaky or not-tested topics.")
        quiz = self._get(quiz_id)
        label = "Review" if "failed" in kinds or "shaky" in kinds else "Next topics"
        seeded = qs.seed_from(quiz, kinds, title=f"{label}: {quiz.title}", store=self.store)
        if seeded is None:
            raise QuizError("There's nothing left to ask about there.")
        self._run(self._build, seeded)
        return seeded.id
