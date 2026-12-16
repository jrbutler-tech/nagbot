"""Nagbot app: the one place that owns the bot and the ledger.

The menu and the brain never touch Nagbot or the Ledger directly. They call
the methods here, and every method returns a message for the user. New
features (checklist, question agents) get their own file and get wired in
here.

    menu  ──┐
            ├──>  NagbotApp  ──>  Nagbot (state machine)
    brain ──┘               └──>  Ledger (sessions, tasks, weekly plan)
"""

from datetime import datetime
from pathlib import Path

from nagbot import TARGET, Mode, Nagbot
from nagbot_brain import handle_reply
from sessions import DEFAULT_SESSION_MINUTES, Ledger

CONTINUE_MINUTES = 30   # what "keep going" adds when a session runs out


class NagbotApp:
    def __init__(self, target: Path = TARGET, ledger: Ledger | None = None):
        self.bot = Nagbot(target)
        self.ledger = ledger or Ledger()
        self.session_id: int | None = None
        # The UI sets this: f(summary) -> minutes to continue, or None to call it.
        self.ask_continue = None
        self.bot.on_progress = self._credit_progress
        self.bot.on_session_end = self._session_ended

    # ---- hooks from the bot ----
    def _credit_progress(self, minutes: float) -> None:
        if self.session_id is not None:
            self.ledger.add_progress(self.session_id, minutes)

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

    # ---- actions (each returns a message for the user) ----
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

    def stop_session(self, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running."
        self.bot.end_session(now)
        return self._close_session(now)

    def take_break(self, minutes: int, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running. Press Work now first."
        self.bot.start_break(minutes, now)
        return f"Break started: {minutes} minutes."

    def back(self, now: datetime | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode != Mode.BREAK:
            return "You're not on a break."
        self.bot.cut_break_short(now)
        return "Welcome back."

    def keep_going(self, now: datetime | None = None, task: str | None = None) -> str:
        now = now or datetime.now()
        if self.bot.mode == Mode.OFF:
            return "No session is running. Say you want to start working."
        self.bot.restart_checks(now)
        if task:
            self.bot.task_name = task
            return f"Okay, you're on {task} now."
        return "Okay, keep going."

    def switch_file(self, path: str, now: datetime | None = None) -> None:
        self.bot.switch_target(path, now or datetime.now())

    def set_weekly_hours(self, hours: float, now: datetime | None = None) -> str:
        now = now or datetime.now()
        self.ledger.set_week_plan(now.date(), hours)
        return f"Weekly goal set: {hours:g} hours."

    def reply(self, text: str) -> str:
        return handle_reply(text, self)

    # ---- heartbeat and display ----
    def tick(self, now: datetime | None = None) -> None:
        self.bot.tick(now or datetime.now())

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
