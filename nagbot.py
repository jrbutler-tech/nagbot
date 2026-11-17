"""Nagbot: a nosy study buddy that watches a file's last-modified time.

Run:  python3 nagbot.py
Commands while running:
    break 15      start a 15-minute break
    back          cut a break short
    switch PATH   start watching a different file
    status        print the current mode
    quit
"""

import subprocess
import threading
import time
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

# ---------------- Config (edit these) ----------------
TARGET = Path("~/Google Drive/My Drive/GoodNotes").expanduser()
WORK_START = (15, 0)   # 3:00 PM
WORK_END = (18, 0)     # 6:00 PM
# Working: check interval steps down on each silent check
LADDER = [20, 15, 10, 8]
NAG_INTERVAL = 8           # Nagging: always this many minutes
START_GRACE = 15           # minutes before the first check when the window opens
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

    # ---- schedule gate ----
    @staticmethod
    def in_window(now: datetime) -> bool:
        start = now.replace(
            hour=WORK_START[0], minute=WORK_START[1], second=0, microsecond=0)
        end = now.replace(
            hour=WORK_END[0], minute=WORK_END[1], second=0, microsecond=0)
        return start <= now < end

    # ---- mode changes ----
    def _enter_working(self, now: datetime, first_check_in: int) -> None:
        """ When is the bot active"""
        self.mode = Mode.WORKING
        self.anchor = now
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
            # Gate first: outside the window, Nagbot is off.
            if not self.in_window(now):
                if self.mode != Mode.OFF:
                    notify("Work window over. Nagbot is off.")
                self.mode = Mode.OFF
                return

            if self.mode == Mode.OFF:
                self._enter_working(now, first_check_in=START_GRACE)
                notify("Work time! Get started.")
                return

            if self.mode == Mode.BREAK:
                if now >= self.break_end:
                    self._enter_nagging(anchor=self.break_end)
                    notify("Break's over. Get ready to work.")
                return

            if now < self.next_check:
                return

            if self.mode == Mode.WORKING:
                if self.progressed_since_anchor():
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

    # ---- your commands ----
    def start_break(self, minutes: int, now: datetime) -> None:
        with self.lock:
            self.mode = Mode.BREAK
            self.break_end = now + timedelta(minutes=minutes)
        print(f"[Nagbot] Break until {self.break_end:%H:%M}.")

    def cut_break_short(self, now: datetime) -> None:
        # CHOICE: coming back early restarts Working with a fresh 20-minute ladder.
        with self.lock:
            if self.mode == Mode.BREAK:
                self._enter_working(now, first_check_in=LADDER[0])
        print("[Nagbot] Welcome back.")

    def switch_target(self, path: str, now: datetime) -> None:
        # CHOICE: a new file starts fresh. Old edits never count (anchor = now).
        with self.lock:
            self.target = Path(path).expanduser()
            self._enter_working(now, first_check_in=LADDER[0])
        print(f"[Nagbot] Now watching {self.target.name}.")

    def status(self) -> str:
        changed = self.last_change()
        changed_txt = f"{changed:%H:%M}" if changed else "file not found"
        nxt = f"{self.next_check:%H:%M}" if self.next_check else "-"
        return f"mode={self.mode.value} | last change={changed_txt} | next check={nxt}"


def command_loop(bot: Nagbot) -> None:
    while True:
        try:
            line = input().strip()
        except EOFError:
            return
        now = datetime.now()
        if line.startswith("break"):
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
    print("Nagbot running. Commands: break N, back, switch PATH, status, quit")
    try:
        while True:
            bot.tick(datetime.now())
            time.sleep(POLL_SECONDS)
    except (KeyboardInterrupt, SystemExit):
        print("Bye!")


if __name__ == "__main__":
    main()
