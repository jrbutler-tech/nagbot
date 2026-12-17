"""Nagbot menu bar app. Display only: it shows state and forwards clicks.

Setup:  pip3 install rumps
Run:    python3 nagbot_menu.py     (keep it in the same folder as the other nagbot files)
"""

import importlib.util
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

import rumps

import dashboard
from nagbot import POLL_SECONDS, TARGET, Mode, notify
from nagbot_app import CONTINUE_MINUTES, NagbotApp

# What the menu bar shows for each mode. Swap in any emoji or short text you like.
ICONS = {
    Mode.OFF: "😴",
    Mode.WORKING: "📖",
    Mode.BREAK: "☕",
    Mode.NAGGING: "😠",
}


class NagbotMenu(rumps.App):
    def __init__(self):
        super().__init__(
            "Nagbot", title=ICONS[Mode.OFF], quit_button="Quit Nagbot")
        # The one shared brain. The menu never touches the bot or ledger directly.
        self.core = NagbotApp(TARGET)
        self.core.ask_continue = self.ask_continue
        self.window_status = None
        self.dashboard_url = dashboard.start(self.core)

        # A menu item with no callback is greyed out, so this works as a read-only status line.
        self.status_item = rumps.MenuItem("Starting...")

        self.dashboard_item = rumps.MenuItem(
            "Open dashboard", callback=self.on_open_dashboard)
        self.work_item = rumps.MenuItem("Work now", callback=self.on_work_now)
        self.work_timer_item = rumps.MenuItem(
            "Work now (set timer)...", callback=self.on_work_timer)
        self.stop_item = rumps.MenuItem(
            "End session", callback=self.on_stop)

        self.break_menu = rumps.MenuItem("Take a break")
        for minutes in (15, 30):
            self.break_menu.add(
                rumps.MenuItem(f"{minutes} minutes",
                               callback=self._break_callback(minutes))
            )
        self.break_menu.add(rumps.MenuItem(
            "Custom...", callback=self.on_custom_break))

        # greyed out until you're on a break
        self.back_item = rumps.MenuItem("I'm back")
        self.switch_item = rumps.MenuItem(
            "Switch file...", callback=self.on_switch)
        self.goal_item = rumps.MenuItem(
            "Set weekly hours...", callback=self.on_set_weekly)
        self.reply_item = rumps.MenuItem(
            "Reply to Nagbot...", callback=self.on_reply)

        self.menu = [
            self.status_item,
            self.dashboard_item,
            None,  # separator line
            self.work_item,
            self.work_timer_item,
            self.stop_item,
            None,
            self.break_menu,
            self.back_item,
            self.switch_item,
            None,
            self.goal_item,
            self.reply_item,
        ]

        # The same heartbeat your terminal version had, now driven by a timer.
        self.timer = rumps.Timer(self.on_tick, POLL_SECONDS)
        self.timer.start()
        self.refresh()

    # ---- keep the menu in sync with the bot's mode ----
    def refresh(self) -> None:
        bot = self.core.bot
        # Show the minutes left next to the icon while a session is running.
        left = self.core.minutes_left(datetime.now())
        self.title = ICONS[bot.mode] + \
            (f" {left}m" if left is not None else "")
        self.status_item.title = self.core.status_line(datetime.now())
        # "I'm back" only makes sense during a break.
        self.back_item.set_callback(
            self.on_back if bot.mode == Mode.BREAK else None)

    def report(self, message: str) -> None:
        """Show what the app said, then redraw."""
        notify(message)
        self.refresh()

    def on_tick(self, _sender) -> None:
        self.core.tick(datetime.now())
        self.refresh()

    # ---- menu actions ----
    def on_open_dashboard(self, _sender) -> None:
        # A native window if pywebview is installed, otherwise the browser.
        if self.window_status == None or self.window_status.poll() != None:
            if importlib.util.find_spec("webview"):
                helper = Path(__file__).with_name("dashboard_window.py")
                cur_window = subprocess.Popen(
                    [sys.executable, str(helper), self.dashboard_url])
                self.window_status = cur_window
            else:
                webbrowser.open(self.dashboard_url)
        else:
            self.report("Dashboard is already open")
            return None

    def on_work_now(self, _sender) -> None:
        self.report(self.core.work_now())

    def on_work_timer(self, _sender) -> None:
        window = rumps.Window(
            message="How many minutes will you work?",
            title="Work session",
            default_text="60",
            ok="Start",
            cancel="Cancel",
        )
        response = window.run()
        if response.clicked and response.text.strip().isdigit():
            self.report(self.core.work_now(int(response.text.strip())))

    def on_stop(self, _sender) -> None:
        self.report(self.core.stop_session())

    def _break_callback(self, minutes: int):
        def callback(_sender):
            self.report(self.core.take_break(minutes))

        return callback

    def on_custom_break(self, _sender) -> None:
        window = rumps.Window(
            message="How many minutes?",
            title="Custom break",
            default_text="20",
            ok="Start",
            cancel="Cancel",
        )
        response = window.run()
        if response.clicked and response.text.strip().isdigit():
            self.report(self.core.take_break(int(response.text.strip())))

    def on_back(self, _sender) -> None:
        self.report(self.core.back())

    def on_set_weekly(self, _sender) -> None:
        window = rumps.Window(
            message="How many hours do you want to work this week?",
            title="Weekly goal",
            default_text="10",
            ok="Set",
            cancel="Cancel",
        )
        response = window.run()
        try:
            hours = float(response.text.strip())
        except ValueError:
            return
        if response.clicked and hours > 0:
            self.report(self.core.set_weekly_hours(hours))

    def ask_text(self, prompt: str, title: str, default: str = "") -> str | None:
        script = (
            f'text returned of (display dialog "{prompt}" default answer "{default}" '
            f'with title "{title}" buttons {{"Cancel", "Send"}} default button "Send")'
        )
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else None  # None means Cancel

    def ask_continue(self, summary: str) -> int | None:
        """Session ran out: keep going or call it? Returns minutes to add, or None."""
        keep = f"Keep going {CONTINUE_MINUTES} min"
        script = (
            f'button returned of (display dialog "{summary}" with title "Nagbot" '
            f'buttons {{"Call it", "{keep}"}} default button "{keep}")'
        )
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True)
        if result.returncode == 0 and "Keep going" in result.stdout:
            return CONTINUE_MINUTES
        return None

    def on_reply(self, _sender) -> None:
        text = self.ask_text("Tell Nagbot what's going on:", "Reply to Nagbot")
        if text:
            self.report(self.core.reply(text))

    def on_switch(self, _sender) -> None:
        # The native macOS file picker, so you never type a path.
        result = subprocess.run(
            ["osascript", "-e",
                'POSIX path of (choose file with prompt "Which file are you working on?")'],
            capture_output=True,
            text=True,
        )
        path = result.stdout.strip()
        if result.returncode == 0 and path:  # nonzero means you hit Cancel
            self.core.switch_file(path)
            self.refresh()


if __name__ == "__main__":
    NagbotMenu().run()
