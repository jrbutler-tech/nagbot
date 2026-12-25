"""Nagbot app: the one place that owns the bot and the ledger.

The menu, the dashboard, and the brain never touch Nagbot or the Ledger
directly. They call the methods here, and every action returns a message for
the user. New features get their own file and get wired in here.

    menu ───────┐
    dashboard ──┼──>  NagbotApp  ──>  Nagbot (state machine)
    brain ──────┘               └──>  Ledger (sessions, tasks, weekly plan)

The menu timer and the dashboard's web server run on different threads, so
every public action takes `self.lock`. It is an RLock because the heartbeat
can start a new session from inside its own tick.
"""

import math
import os
import threading
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path

from nagbot.core import TARGET, Mode, Nagbot
from nagbot.brain import handle_reply
from quiz.manager import QuizError, QuizManager
from nagbot.sessions import DEFAULT_SESSION_MINUTES, HISTORY_DAYS, Ledger

CONTINUE_MINUTES = 30   # what "keep going" adds when a session runs out
MAX_OPEN_TASKS = 10     # long-term plans belong on a calendar
MAX_WATCHED_TASKS = 5   # of those, how many may watch a file
TOPICS = ("study", "work", "personal")   # "reminder" arrives with reminders
DEFAULT_TOPIC = "personal"               # the default never searches the web
PRACTICE_ENABLED = True                  # a finished task offers Practice questions


def locked(method):
    """Run a NagbotApp method while holding the app lock."""
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    return wrapper


class NagbotApp:
    def __init__(self, target: Path = TARGET, ledger: Ledger | None = None,
                 quizzes: QuizManager | None = None):
        self.lock = threading.RLock()
        self.quizzes = quizzes or QuizManager()
        self.bot = Nagbot(target)
        self.ledger = ledger or Ledger()
        self.session_id: int | None = None
        # The UI sets this: f(summary) -> minutes to continue, or None to call it.
        self.ask_continue = None
        self.bot.on_progress = self._credit_progress
        self.bot.on_session_end = self._session_ended
        self.ledger.purge(datetime.now())
        self._sync_watch()

    # ---- hooks from the bot ----
    def _credit_progress(self, minutes: float, task_id: int | None = None) -> None:
        if self.session_id is not None:
            self.ledger.add_progress(self.session_id, minutes, task_id)

    def _sync_watch(self) -> None:
        """Tell the bot which files to watch: every open task that has one."""
        self.bot.set_watched({
            t.id: (t.title, Path(t.path))
            for t in self.ledger.open_tasks() if t.path})

    def _close_session(self, now: datetime) -> str:
        session = self.ledger.end_session(self.session_id, now)
        self.session_id = None
        return (f"Session over: progress seen for {session.observed_minutes:.0f} "
                f"of {session.planned_minutes} planned minutes.")

    def _session_ended(self, now: datetime) -> None:
        """The timer ran out: ask whether to keep going or call it."""
        summary = self._close_session(now)
        minutes = self.ask_continue(summary) if self.ask_continue else None
        if minutes:
            self.work_now(minutes, now)

    # ---- sessions and breaks (each returns a message for the user) ----
    @locked
    def work_now(self, minutes: int | None = None, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode != Mode.OFF:
            return "You're already in a session."
        minutes = minutes or DEFAULT_SESSION_MINUTES
        self.session_id = self.ledger.start_session(now, minutes).id
        self.bot.start_session(minutes, now)
        message = f"Session started: {minutes} minutes."
        if not self.ledger.should_wake(now.date()):
            message += " (No open tasks or weekly goal yet, so this one is open-ended.)"
        return message

    @locked
    def stop_session(self, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running."
        self.bot.end_session(now)
        return self._close_session(now)

    @locked
    def take_break(self, minutes: int, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running. Press Work now first."
        self.bot.start_break(minutes, now)
        return f"Break started: {minutes} minutes."

    @locked
    def back(self, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode != Mode.BREAK:
            return "You're not on a break."
        self.bot.cut_break_short(now)
        return "Welcome back."

    @locked
    def keep_going(self, now: datetime | None = None, task: str | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running. Say you want to start working."
        self.bot.restart_checks(now)
        if task:
            self.bot.task_name = task
            return f"Okay, you're on {task} now."
        return "Okay, keep going."

    @locked
    def switch_file(self, path: str, now: datetime | None = None) -> None:
        self.bot.switch_target(path, now or datetime.now())

    # ---- goals and tasks ----
    @locked
    def set_weekly_hours(self, hours: float, now: datetime | None = None) -> str:
        now = now or datetime.now()
        self.ledger.set_week_plan(now.date(), hours)
        return f"Weekly goal set: {hours:g} hours."

    @locked
    def add_task(self, title: str, now: datetime | None = None,
                 path: str | None = None, topic: str = DEFAULT_TOPIC) -> str:
        """Add a task, optionally with the file to watch for it.

        Raises ValueError (with a message fit to show the user) if the task
        can't be added.
        """
        title = title.strip()
        if not title:
            raise ValueError("A task needs a name.")
        if topic not in TOPICS:
            raise ValueError("Pick a topic: Study, Work, or Personal.")
        open_tasks = self.ledger.open_tasks()
        if len(open_tasks) >= MAX_OPEN_TASKS:
            raise ValueError(
                f"You already have {MAX_OPEN_TASKS} open tasks. Finish or remove "
                "one first. Long-term plans belong on your calendar.")
        if path is not None:
            if not os.path.isfile(path):
                raise ValueError("Nagbot can't find that file anymore.")
            if sum(1 for t in open_tasks if t.path) >= MAX_WATCHED_TASKS:
                raise ValueError(
                    f"{MAX_WATCHED_TASKS} tasks are already watching a file. "
                    "Finish or remove one, or add this task without a file.")
        self.ledger.add_task(title, now or datetime.now(),
                             path=path, topic=topic)
        self._sync_watch()
        return f"Added: {title}"

    @locked
    def remove_task(self, task_id: int, now: datetime | None = None) -> str:
        task = next((t for t in self.ledger.tasks
                     if t.id == task_id and t.status == "open"), None)
        if task is None:
            return "That task isn't open."
        self.ledger.remove_task(task_id, now or datetime.now())
        self._sync_watch()
        return f"Removed: {task.title}"

    # ---- quizzes ----
    # None of these hold the app lock while the model works: a quiz answer can take many seconds,
    # and the heartbeat must keep running. Each takes the lock only for its own short steps.
    def request_practice(self, task_id: int, notes: str | None = None,
                         now: datetime | None = None) -> dict:
        """Start a quiz for a finished task from pasted notes. Returns the new quiz's id."""
        with self.lock:
            task = next((t for t in self.ledger.tasks
                         if t.id == task_id and t.status == "done"), None)
        if task is None:
            return {"message": "Practice questions are only for finished tasks."}
        if not (notes or "").strip():
            raise QuizError("Paste your notes for this task to get practice questions.")
        quiz_id = self.quizzes.start(task_id, task.title, notes)
        return {"message": f"Making questions from your notes for: {task.title}", "quiz_id": quiz_id}

    def quiz_view(self, quiz_id: int) -> dict:
        return self.quizzes.view(quiz_id)

    def quiz_answer(self, quiz_id: int, text: str, now: datetime | None = None) -> dict:
        quiz = self.quizzes._get(quiz_id)
        self.bot.quiz_activity(now or datetime.now(), quiz.task_id)
        return self.quizzes.answer(quiz_id, text)

    def quiz_summary(self, quiz_id: int, part: int | None = None) -> dict:
        return self.quizzes.summary(quiz_id, part)

    def quiz_pause(self, now: datetime | None = None) -> str:
        self.bot.quiz_paused(now or datetime.now())
        return "Paused. Your place is saved."

    def quiz_follow_up(self, quiz_id: int, kinds=("not_tested",)) -> dict:
        return {"message": "Making fresh questions.", "quiz_id": self.quizzes.follow_up(quiz_id, kinds)}

    @locked
    def complete_task(self, task_id: int, now: datetime | None = None) -> str:
        task = next((t for t in self.ledger.tasks
                     if t.id == task_id and t.status == "open"), None)
        if task is None:
            return "That task isn't open."
        # HOOK: the "done" flow (question agents) will start here.
        self.ledger.complete_task(task_id, now or datetime.now())
        self._sync_watch()
        return f"Done: {task.title}"

    def reply(self, text: str) -> str:
        # Not locked: the model call can be slow, and each action it triggers
        # takes the lock by itself.
        return handle_reply(text, self)

    # ---- heartbeat and display ----
    @locked
    def tick(self, now: datetime | None = None) -> None:
        now = now or datetime.now()
        self.ledger.purge(now)          # drops History older than a week
        self.bot.tick(now)

    @locked
    def minutes_left(self, now: datetime | None = None) -> int | None:
        """Whole minutes left in the session (rounded up), or None if Off."""
        if self.bot.session_end is None:
            return None
        seconds = (self.bot.session_end -
                   (now or datetime.now())).total_seconds()
        return max(0, math.ceil(seconds / 60))

    @locked
    def status_line(self, now: datetime | None = None) -> str:
        now = now or datetime.now()
        day = now.date()
        parts = [self.bot.status(),
                 f"today {self.ledger.observed_hours_on(day):.1f}h"]
        plan = self.ledger.plan_for(day)
        if plan:
            low, high = self.ledger.week_hours(day)
            parts.append(f"week {low:.1f}-{high:.1f}/{plan.weekly_hours:g}h")
        return " | ".join(parts)

    @locked
    def snapshot(self, now: datetime | None = None) -> dict:
        """Everything the dashboard shows, as plain JSON-ready data."""
        now = now or datetime.now()
        bot, day = self.bot, now.date()

        def seconds_until(moment):
            return max(0, int((moment - now).total_seconds())) if moment else None

        session = None
        if self.session_id is not None:
            s = next(x for x in self.ledger.sessions if x.id == self.session_id)
            session = {"planned_minutes": s.planned_minutes,
                       "observed_minutes": round(s.observed_minutes)}

        plan = self.ledger.plan_for(day)
        low, high = self.ledger.week_hours(day)
        open_tasks = self.ledger.open_tasks()
        history = []
        for t in self.ledger.history():
            ended = self.ledger.ended_time(t)
            left = (ended + timedelta(days=HISTORY_DAYS) -
                    now).total_seconds() / 86400
            history.append({
                "id": t.id, "title": t.title, "how": t.status,
                "ended": ended.isoformat(), "days_left": max(0, math.ceil(left)),
                "practice": t.status == "done" and PRACTICE_ENABLED,
            })
        return {
            "mode": bot.mode.name.lower(),          # off, working, break, nagging
            "seconds_left": seconds_until(bot.session_end),
            "break_seconds_left": (seconds_until(bot.break_end)
                                   if bot.mode == Mode.BREAK else None),
            "session": session,
            "file": bot.target.name,
            "default_minutes": DEFAULT_SESSION_MINUTES,
            "today_hours": round(self.ledger.observed_hours_on(day), 2),
            "week": {
                "goal": plan.weekly_hours if plan else None,
                "low": round(low, 2),
                "high": round(high, 2),
                "suggested_today": (self.ledger.suggested_hours_today(day)
                                    if plan else None),
            },
            "tasks": {
                "open": [{"id": t.id, "title": t.title, "topic": t.topic,
                          "file": os.path.basename(t.path) if t.path else None}
                         for t in open_tasks],
                "max_open": MAX_OPEN_TASKS,
                "max_watched": MAX_WATCHED_TASKS,
                "watching": sum(1 for t in open_tasks if t.path),
                "focus": bot.focus,
                "history": history,
                "history_days": HISTORY_DAYS,
            },
            "quizzes": self.quizzes.listing(),
            "review": self.quizzes.review(),
        }
