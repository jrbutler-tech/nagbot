"""Nagbot menu bar app.

Setup:  pip3 install rumps
Run:    python3 nagbot_menu.py     (keep it in the same folder as nagbot.py)
"""

import subprocess
from datetime import datetime

import rumps

from nagbot import POLL_SECONDS, TARGET, Mode, Nagbot, notify
from nagbot_brain import handle_reply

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
        self.bot = Nagbot(TARGET)

        # A menu item with no callback is greyed out, so this works as a read-only status line.
        self.status_item = rumps.MenuItem("Starting...")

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
        self.reply_item = rumps.MenuItem(
            "Reply to Nagbot...", callback=self.on_reply)

        self.menu = [
            self.status_item,
            None,  # separator line
            self.break_menu,
            self.back_item,
            self.switch_item,
            None,
            self.reply_item,
        ]

        # The same heartbeat your terminal version had, now driven by a timer.
        self.timer = rumps.Timer(self.on_tick, POLL_SECONDS)
        self.timer.start()
        self.refresh()

    # ---- keep the menu in sync with the bot's mode ----
    def refresh(self) -> None:
        bot = self.bot
        self.title = ICONS[bot.mode]
        self.status_item.title = bot.status()
        # "I'm back" only makes sense during a break.
        self.back_item.set_callback(
            self.on_back if bot.mode == Mode.BREAK else None)

    def on_tick(self, _sender) -> None:
        self.bot.tick(datetime.now())
        self.refresh()

    # ---- menu actions ----
    def _break_callback(self, minutes: int):
        def callback(_sender):
            self.bot.start_break(minutes, datetime.now())
            self.refresh()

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
            self.bot.start_break(int(response.text.strip()), datetime.now())
            self.refresh()

    def on_back(self, _sender) -> None:
        self.bot.cut_break_short(datetime.now())
        self.refresh()

    def ask_text(self, prompt: str, title: str, default: str = "") -> str | None:
        script = (
            f'text returned of (display dialog "{prompt}" default answer "{default}" '
            f'with title "{title}" buttons {{"Cancel", "Send"}} default button "Send")'
        )
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else None  # None means Cancel

    def on_reply(self, _sender) -> None:
        text = self.ask_text("Tell Nagbot what's going on:", "Reply to Nagbot")
        if text:
            message = handle_reply(text, self.bot)
            notify(message)
            self.refresh()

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
            self.bot.switch_target(path, datetime.now())
            self.refresh()


if __name__ == "__main__":
    NagbotMenu().run()
