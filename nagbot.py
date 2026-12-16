"""Nagbot: a nosy study buddy that watches a file's last-modified time.

Run:  python3 nagbot.py
Commands while running:
    work 60       start a 60-minute work session
    stop          end the session
    break 15      start a 15-minute break
    back          cut a break short
    switch PATH   start watching a different file
    status        print the current mode
    quit

Off now means "no session is running" (it used to mean "outside work hours").
"""

import subprocess
import threading
import time
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

# ---------------- Config (edit these) ----------------
TARGET = Path("~/Google Drive/My Drive/GoodNotes").expanduser()
# Working: check interval steps down on each silent check
LADDER = [20, 15, 10, 8]
NAG_INTERVAL = 8           # Nagging: always this many minutes
START_GRACE = 15           # minutes before the first check when a session starts
POLL_SECONDS = 15          # how often the loop wakes up
# ------------------------------------------------------


class Mode(Enum):
    """Different types of modes for the Nagbot"""
    OFF = "off"
    WORKING = "working"
    BREAK = "on break"
    NAGGING = "nagging"


def notify(message: str) -> None:
    print(f"[Nagbot] {message}")
    script = f'display notification "{message}" with title "Nagbot"'
    subprocess.run(["osascript", "-e", script], check=False)


class Nagbot:
    def __init__(self, target: Path):
        self.target = target  # Where do you want the bot to look
        self.mode = Mode.OFF
        self.anchor = None        # What file changes count as progress
        # position on the LADDER (How much does the bot nag you)
        self.next_check = None
        self.step = 0
        self.break_end = None
        self.session_end = None   # when the current session runs out
        self.last_credit = None   # last time progress was credited
        self.task_name = None
        # Hooks the app can set. Both are optional.
        self.on_progress = None       # called with minutes of observed progress
        self.on_session_end = None    # called with `now` when the session runs out
        self.lock = threading.Lock()

    # ---- sensing ----
    def last_change(self) -> datetime | None:
        """Finds folder's version history"""
        try:
            return datetime.fromtimestamp(self.target.stat().st_mtime)
        except FileNotFoundError:
            return None

    def progressed_since_anchor(self) -> bool:
        """Checks if folder's version history changed"""
        changed = self.last_change()
        return changed is not None and changed >= self.anchor

    # ---- mode changes ----
    def _enter_working(self, now: datetime, first_check_in: int) -> None:
        """ When is the bot active"""
        self.mode = Mode.WORKING
        self.anchor = now
        self.last_credit = now
        self.step = 0
        self.next_check = now + timedelta(minutes=first_check_in)

    def _enter_nagging(self, anchor: datetime) -> None:
        """ When is the bot nagging you"""
        self.mode = Mode.NAGGING
        self.anchor = anchor
        self.next_check = anchor + timedelta(minutes=NAG_INTERVAL)

    # ---- the heartbeat ----
    def tick(self, now: datetime) -> None:
        with self.lock:
            ended = self._tick(now)
        # Outside the lock, so the hook is free to call back into Nagbot.
        if ended and self.on_session_end:
            self.on_session_end(now)

    def _tick(self, now: datetime) -> bool:
        """One heartbeat. Returns True if the session ran out on this tick."""
        # Gate first: no session running means Nagbot is off.
        if self.mode == Mode.OFF:
            return False

        if now >= self.session_end:
            self.mode = Mode.OFF
            self.session_end = None
            notify("Session over. Nagbot is off.")
            return True

        if self.mode == Mode.BREAK:
            if now >= self.break_end:
                self._enter_nagging(anchor=self.break_end)
                notify("Break's over. Get ready to work.")
            return False

        if now < self.next_check:
            return False

        if self.mode == Mode.WORKING:
            if self.progressed_since_anchor():
                # Credit the time since the last credit, capped at one
                # interval so a sleeping laptop can't inflate the total.
                if self.on_progress:
                    minutes = (now - self.last_credit).total_seconds() / 60
                    self.on_progress(min(minutes, LADDER[0]))
                self.last_credit = now
                # Evidence of work: move the anchor up and reset the ladder.
                self.anchor = self.last_change()
                self.step = 0
                self.next_check = now + timedelta(minutes=LADDER[0])
            else:
                self.step = min(self.step + 1, len(LADDER) - 1)
                notify(f"Quiet for a while. Still on {self.target.stem}?")
                if self.step == len(LADDER) - 1:
                    self._enter_nagging(anchor=self.anchor)
                    self.next_check = now + timedelta(minutes=NAG_INTERVAL)
                else:
                    self.next_check = now + \
                        timedelta(minutes=LADDER[self.step])

        elif self.mode == Mode.NAGGING:
            if self.progressed_since_anchor():
                self._enter_working(self.last_change(),
                                    first_check_in=LADDER[0])
                self.next_check = now + timedelta(minutes=LADDER[0])
                notify("Nice, I see progress. Back to normal checks.")
            else:
                notify("Still nothing. Time to get back to work!")
                self.next_check = now + timedelta(minutes=NAG_INTERVAL)
        return False

    # ---- your commands ----
    def start_session(self, minutes: int, now: datetime) -> None:
        with self.lock:
            self.session_end = now + timedelta(minutes=minutes)
            self._enter_working(now, first_check_in=START_GRACE)
        notify(f"Work time! {minutes} minutes. Get started.")

    def end_session(self, now: datetime) -> None:
        with self.lock:
            self.mode = Mode.OFF
            self.session_end = None
        print("[Nagbot] Session ended.")

    def start_break(self, minutes: int, now: datetime) -> None:
        with self.lock:
            if self.mode == Mode.OFF:
                print("[Nagbot] No session running. Start one first.")
                return
            new_end = now + timedelta(minutes=minutes)
            # A break doesn't eat into the session: the session runs longer.
            if self.mode == Mode.BREAK:
                self.session_end += new_end - self.break_end
            else:
                self.session_end += timedelta(minutes=minutes)
            self.mode = Mode.BREAK
            self.break_end = new_end
        print(f"[Nagbot] Break until {new_end:%H:%M}.")

    def cut_break_short(self, now: datetime) -> None:
        # CHOICE: coming back early restarts Working with a fresh 20-minute ladder.
        with self.lock:
            if self.mode == Mode.BREAK:
                # Give back the part of the break that wasn't used.
                self.session_end -= max(timedelta(0), self.break_end - now)
                self._enter_working(now, first_check_in=LADDER[0])
        print("[Nagbot] Welcome back.")

    def restart_checks(self, now: datetime) -> None:
        """Fresh ladder, same as a new declaration ("still working", "switching")."""
        with self.lock:
            if self.mode != Mode.OFF:
                self._enter_working(now, first_check_in=LADDER[0])

    def switch_target(self, path: str, now: datetime) -> None:
        # CHOICE: a new file starts fresh. Old edits never count (anchor = now).
        with self.lock:
            self.target = Path(path).expanduser()
            if self.mode != Mode.OFF:
                self._enter_working(now, first_check_in=LADDER[0])
        print(f"[Nagbot] Now watching {self.target.name}.")

    def status(self) -> str:
        changed = self.last_change()
        changed_txt = f"{changed:%H:%M}" if changed else "file not found"
        nxt = f"{self.next_check:%H:%M}" if self.next_check else "-"
        until = f"{self.session_end:%H:%M}" if self.session_end else "-"
        return (f"mode={self.mode.value} | last change={changed_txt} | "
                f"next check={nxt} | session until={until}")


def command_loop(bot: Nagbot) -> None:
    while True:
        try:
            line = input().strip()
        except EOFError:
            return
        now = datetime.now()
        if line.startswith("work"):
            parts = line.split()
            minutes = int(parts[1]) if len(
                parts) > 1 and parts[1].isdigit() else 60
            bot.start_session(minutes, now)
        elif line == "stop":
            bot.end_session(now)
        elif line.startswith("break"):
            parts = line.split()
            minutes = int(parts[1]) if len(
                parts) > 1 and parts[1].isdigit() else 15
            bot.start_break(minutes, now)
        elif line == "back":
            bot.cut_break_short(now)
        elif line.startswith("switch "):
            bot.switch_target(line[len("switch "):], now)
        elif line == "status":
            print(bot.status())
        elif line == "quit":
            raise SystemExit


def main() -> None:
    bot = Nagbot(TARGET)
    threading.Thread(target=command_loop, args=(bot,), daemon=True).start()
    print("Nagbot running. Commands: work N, stop, break N, back, switch PATH, status, quit")
    try:
        while True:
            bot.tick(datetime.now())
            time.sleep(POLL_SECONDS)
    except (KeyboardInterrupt, SystemExit):
        print("Bye!")


if __name__ == "__main__":
    main()
