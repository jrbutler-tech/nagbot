"""Nagbot's record keeping: tasks, work sessions, and the weekly plan.

Pure logic. No menu, no Ollama, no timers. Everything is passed `now`
explicitly (like Nagbot.tick does) so it can be tested without waiting.

Stored:  tasks, sessions, weekly plans.
Derived: day/week totals, credited hours, hours remaining, whether Nagbot
         should wake. Derived numbers are always computed from the stored
         records, so they can never drift out of sync.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

DATA_FILE = Path("~/.nagbot/data.json").expanduser()
DEFAULT_SESSION_MINUTES = 60

# Rule from the design: if the weekly hours target is met but tasks are still
# open, do open tasks keep Nagbot awake? Flip this one line to change it.
OPEN_TASKS_KEEP_AWAKE = True

# Finished, removed, and expired tasks stay visible in History this long.
HISTORY_DAYS = 7

# If a reported time is this far from the predicted range, the gap is treated
# as "extreme": credit falls back to observed time only, and the task is
# flagged so the debrief can focus on the task instead of the number.
EXTREME_GAP_FACTOR = 2.0


# ---------------- records ----------------
@dataclass
class Task:
    id: int
    title: str
    status: str = "open"                 # "open", "done", or "removed"
    created: str = ""
    done_at: str | None = None
    predicted_low: float | None = None   # hours, Nagbot's guess
    predicted_high: float | None = None
    reported: float | None = None        # hours, what the user says it took
    observed_minutes: float = 0.0        # time blocks where progress was seen
    path: str | None = None              # the file Nagbot watches for this task
    # study, work, personal (reminder comes later)
    topic: str = "personal"
    ended_at: str | None = None          # when it was finished, removed, or expired


@dataclass
class Session:
    id: int
    start: str
    planned_minutes: int
    task_ids: list[int] = field(default_factory=list)
    observed_minutes: float = 0.0        # actual time worked (progress seen)
    end: str | None = None


@dataclass
class WeekPlan:
    week_start: str                      # ISO date of that week's Monday
    weekly_hours: float = 0.0
    daily_hours: dict[str, float] = field(
        default_factory=dict)  # ISO date -> hours


def week_start_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


# ---------------- the ledger ----------------
class Ledger:
    def __init__(self, path: Path = DATA_FILE):
        self.path = Path(path)
        self.tasks: list[Task] = []
        self.sessions: list[Session] = []
        self.plans: dict[str, WeekPlan] = {}
        # Estimated hours from tasks that were purged, kept as plain numbers:
        # week start (ISO date) -> [low, high] hours not already in sessions.
        self.credit_archive: dict[str, list[float]] = {}
        self._load()

    # ---- persistence ----
    def _load(self) -> None:
        if not self.path.exists():
            return
        raw = json.loads(self.path.read_text())
        self.tasks = [Task(**t) for t in raw.get("tasks", [])]
        self.sessions = [Session(**s) for s in raw.get("sessions", [])]
        self.plans = {k: WeekPlan(**v)
                      for k, v in raw.get("plans", {}).items()}
        self.credit_archive = raw.get("credit_archive", {})

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "tasks": [asdict(t) for t in self.tasks],
            "sessions": [asdict(s) for s in self.sessions],
            "plans": {k: asdict(p) for k, p in self.plans.items()},
            "credit_archive": self.credit_archive,
        }
        # write to a temp file first so a crash can't leave half a file
        fd, tmp = tempfile.mkstemp(dir=self.path.parent)
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.path)

    # ---- tasks ----
    def add_task(self, title: str, now: datetime,
                 predicted: tuple[float, float] | None = None,
                 path: str | None = None, topic: str = "personal") -> Task:
        task = Task(id=max((t.id for t in self.tasks), default=0) + 1,
                    title=title, created=now.isoformat(), path=path, topic=topic)
        if predicted:
            task.predicted_low, task.predicted_high = predicted
        self.tasks.append(task)
        self.save()
        return task

    def get_task(self, task_id: int) -> Task:
        return next(t for t in self.tasks if t.id == task_id)

    def complete_task(self, task_id: int, now: datetime,
                      reported_hours: float | None = None) -> Task:
        task = self.get_task(task_id)
        task.status = "done"
        task.done_at = now.isoformat()
        task.ended_at = task.done_at
        if reported_hours is not None:
            task.reported = reported_hours
        self.save()
        return task

    def remove_task(self, task_id: int, now: datetime) -> Task:
        """Take an open task off the list. It moves to History."""
        task = self.get_task(task_id)
        task.status = "removed"
        task.ended_at = now.isoformat()
        self.save()
        return task

    def open_tasks(self) -> list[Task]:
        return [t for t in self.tasks if t.status == "open"]

    @staticmethod
    def ended_time(task: Task) -> datetime | None:
        """When a finished or removed task ended (older data used done_at)."""
        stamp = task.ended_at or task.done_at
        return datetime.fromisoformat(stamp) if stamp else None

    def history(self) -> list[Task]:
        """Finished and removed tasks, newest first."""
        ended = [t for t in self.tasks if t.status !=
                 "open" and self.ended_time(t)]
        return sorted(ended, key=self.ended_time, reverse=True)

    def purge(self, now: datetime) -> int:
        """Delete tasks that ended more than HISTORY_DAYS ago.

        A finished task's estimated hours are folded into `credit_archive`
        first, so that week's total does not change when the details go.
        Returns how many tasks were deleted.
        """
        cutoff = now - timedelta(days=HISTORY_DAYS)
        stale = [t for t in self.tasks
                 if t.status != "open" and (self.ended_time(t) or now) <= cutoff]
        for task in stale:
            if task.status == "done" and task.done_at:
                low, high = self.task_credit(task)
                already = task.observed_minutes / 60     # already inside sessions
                week = week_start_of(datetime.fromisoformat(
                    task.done_at).date()).isoformat()
                total = self.credit_archive.setdefault(week, [0.0, 0.0])
                total[0] += low - already
                total[1] += high - already
        if stale:
            gone = {t.id for t in stale}
            self.tasks = [t for t in self.tasks if t.id not in gone]
            self.save()
        return len(stale)

    # ---- sessions ----
    def start_session(self, now: datetime, planned_minutes: int | None = None,
                      task_ids: list[int] | None = None) -> Session:
        session = Session(
            id=max((s.id for s in self.sessions), default=0) + 1,
            start=now.isoformat(),
            planned_minutes=planned_minutes or DEFAULT_SESSION_MINUTES,
            task_ids=task_ids or [],
        )
        self.sessions.append(session)
        self.save()
        return session

    def add_progress(self, session_id: int, minutes: float,
                     task_id: int | None = None) -> None:
        """Call when a check sees progress: credits that block of time.

        With a task id, the time goes to that task. Without one, it is spread
        across the session's tasks.
        """
        session = next(s for s in self.sessions if s.id == session_id)
        session.observed_minutes += minutes
        task = next((t for t in self.tasks if t.id == task_id), None)
        if task is not None:
            task.observed_minutes += minutes
            if task.id not in session.task_ids:
                session.task_ids.append(task.id)
        else:
            still_here = [t for t in self.tasks if t.id in session.task_ids]
            for t in still_here:
                t.observed_minutes += minutes / len(still_here)
        self.save()

    def end_session(self, session_id: int, now: datetime) -> Session:
        session = next(s for s in self.sessions if s.id == session_id)
        session.end = now.isoformat()
        self.save()
        return session

    # ---- weekly plan ----
    def set_week_plan(self, day: date, weekly_hours: float,
                      daily_hours: dict[str, float] | None = None) -> WeekPlan:
        key = week_start_of(day).isoformat()
        plan = self.plans.get(key) or WeekPlan(week_start=key)
        plan.weekly_hours = weekly_hours
        if daily_hours:
            plan.daily_hours.update(daily_hours)
        self.plans[key] = plan
        self.save()
        return plan

    def plan_for(self, day: date) -> WeekPlan | None:
        return self.plans.get(week_start_of(day).isoformat())

    # ---- credit: observed vs estimated ----
    def estimate_range(self, task: Task) -> tuple[float, float, bool] | None:
        """(low, high, disputed) in hours, or None if there is no estimate.

        disputed means the user's report and Nagbot's prediction are
        extremely far apart. The caller should debrief the task instead of
        arguing about the number, and credit falls back to observed time.
        """
        pred = ((task.predicted_low, task.predicted_high)
                if task.predicted_low is not None else None)
        if pred and task.reported is not None:
            low, high = pred
            if (task.reported < low / EXTREME_GAP_FACTOR
                    or task.reported > high * EXTREME_GAP_FACTOR):
                return (low, high, True)
            return (min(low, task.reported), max(high, task.reported), False)
        if pred:
            return (pred[0], pred[1], False)
        if task.reported is not None:
            return (task.reported, task.reported, False)
        return None

    def task_credit(self, task: Task) -> tuple[float, float]:
        """Hours credited to a task as (low, high).

        Observed time is firm. A finished task is credited with whichever is
        larger, the observed time or the estimate, never both, so time that
        was both observed and estimated is not counted twice.
        """
        observed = task.observed_minutes / 60
        if task.status != "done":
            return (observed, observed)
        est = self.estimate_range(task)
        if est is None or est[2]:        # no estimate, or disputed
            return (observed, observed)
        return (max(observed, est[0]), max(observed, est[1]))

    # ---- derived totals ----
    def _in_week(self, iso: str | None, day: date) -> bool:
        return bool(iso) and week_start_of(
            datetime.fromisoformat(iso).date()) == week_start_of(day)

    def observed_hours_on(self, day: date) -> float:
        return sum(s.observed_minutes for s in self.sessions
                   if datetime.fromisoformat(s.start).date() == day) / 60

    def week_hours(self, day: date) -> tuple[float, float]:
        """Credited hours this week as (low, high): observed sessions plus
        the estimate-only part of finished tasks."""
        observed = sum(s.observed_minutes for s in self.sessions
                       if self._in_week(s.start, day)) / 60
        extra_low = extra_high = 0.0
        for t in self.tasks:
            if t.status == "done" and self._in_week(t.done_at, day):
                lo, hi = self.task_credit(t)
                already = t.observed_minutes / 60   # already inside `observed`
                extra_low += lo - already
                extra_high += hi - already
        archived = self.credit_archive.get(
            week_start_of(day).isoformat(), [0.0, 0.0])
        return (observed + extra_low + archived[0], observed + extra_high + archived[1])

    def done_this_week(self, day: date) -> list[Task]:
        return [t for t in self.tasks
                if t.status == "done" and self._in_week(t.done_at, day)]

    def tasks_done_this_week(self, day: date) -> int:
        return len(self.done_this_week(day))

    def hours_remaining(self, day: date) -> float:
        """Weekly hours still to go, planned against the low end of credit."""
        plan = self.plan_for(day)
        if not plan:
            return 0.0
        return max(0.0, plan.weekly_hours - self.week_hours(day)[0])

    def suggested_hours_today(self, day: date) -> float:
        """Remaining hours spread over the days left this week, today included."""
        days_left = 7 - day.weekday()
        return round(self.hours_remaining(day) / days_left, 2)

    # ---- the wake rule ----
    def should_wake(self, day: date) -> bool:
        """Nagbot only wakes when there is something left to do."""
        hours_left = self.hours_remaining(day) > 0
        tasks_open = bool(self.open_tasks())
        if OPEN_TASKS_KEEP_AWAKE:
            return tasks_open or hours_left
        return hours_left or (tasks_open and self.plan_for(day) is None)
