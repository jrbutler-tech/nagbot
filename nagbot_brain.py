"""Nagbot brain: turns what you type into one of a fixed set of actions.

The model only TRANSLATES. It picks from ACTIONS, and everything it says is
validated before any real Nagbot method runs.

Setup:  install Ollama, then  `ollama pull llama3.1:8b`  (or change MODEL)
"""

import json
import urllib.request
from datetime import datetime

from nagbot import LADDER, Mode, Nagbot

# ---------------- Config (edit these) ----------------
MODEL = "qwen3.5:4b"
OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_BREAK = 25   # minutes, used when you don't say a length
MIN_BREAK = 5
MAX_BREAK = 60
# ------------------------------------------------------

ACTIONS = [
    "start_break",
    "end_break_early",
    "switch_task",
    "task_done",
    "still_working",
    "drop_task",
    "unclear",
]

# Ollama forces the model's reply into this shape.
SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ACTIONS},
        "minutes": {"type": ["integer", "null"]},
        "task": {"type": ["string", "null"]},
    },
    "required": ["action"],
}

SYSTEM_PROMPT = """You are the translator for a study-accountability bot called Nagbot.
The user types a short message. Pick exactly ONE action that matches what they mean.

Actions:
- start_break: they want to take a break. Set "minutes" only if they gave a length.
- end_break_early: they are back from a break and ready to work.
- switch_task: they are moving to a different subject or task. Put its name in "task".
- task_done: they finished what they were working on.
- still_working: they are still working on the current task.
- drop_task: they are abandoning the current task.
- unclear: you cannot tell what they mean.

If you are not sure, choose unclear. Never invent other actions."""


def ask_model(user_text: str, bot: Nagbot) -> dict:
    """Send the message plus Nagbot's current state to Ollama; return its parsed JSON."""
    state = f"Nagbot's current state: {bot.status()}"
    payload = {
        "model": MODEL,
        "stream": False,
        "think": False,
        "format": SCHEMA,
        "options": {"temperature": 0, "num_predict": 80},
        "keep_alive": "2m",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"{state}\n\nUser says: {user_text}"},
        ],
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.load(resp)
    return json.loads(body["message"]["content"])


def validate(result: dict) -> dict:
    """The gate: anything the model says gets checked before it can do anything."""
    action = result.get("action")
    if action not in ACTIONS:
        return {"action": "unclear"}

    clean = {"action": action}
    if action == "start_break":
        minutes = result.get("minutes")
        if not isinstance(minutes, int):
            minutes = DEFAULT_BREAK
        clean["minutes"] = max(MIN_BREAK, min(MAX_BREAK, minutes))
    if action == "switch_task":
        task = result.get("task")
        if not isinstance(task, str) or not task.strip():
            # a switch with no destination isn't usable
            return {"action": "unclear"}
        clean["task"] = task.strip()
    return clean


def apply(action: dict, bot: Nagbot, now: datetime) -> str:
    """Run the validated action through Nagbot's existing methods. Returns a message for you."""
    kind = action["action"]

    if kind == "start_break":
        bot.start_break(action["minutes"], now)
        return f"Break started: {action['minutes']} minutes."

    if kind == "end_break_early":
        if bot.mode != Mode.BREAK:
            return "You're not on a break."
        bot.cut_break_short(now)
        return "Welcome back."

    if kind in ("switch_task", "still_working"):
        # Fresh ladder, same as a new declaration. (Uses Nagbot's internals directly.)
        with bot.lock:
            bot._enter_working(now, first_check_in=LADDER[0])
        if kind == "switch_task":
            bot.task_name = action["task"]
            return f"Okay, you're on {action['task']} now."
        return "Okay, keep going."

    if kind == "task_done":
        # PROTOTYPE: only acknowledges for now. What should "done" lead to?
        return "Nice, marked as done. (Nothing else happens yet.)"

    if kind == "drop_task":
        # PROTOTYPE: only acknowledges for now.
        return "Dropped. (Nothing else happens yet.)"

    return "Didn't catch that, try again."


def handle_reply(user_text: str, bot: Nagbot) -> str:
    """The whole pipeline: text in, message out."""
    try:
        raw = ask_model(user_text, bot)
    except Exception as err:  # Ollama not running, model missing, timeout, bad JSON...
        return f"Couldn't reach the model ({err}). Is Ollama running?"
    action = validate(raw)
    print(f"[Nagbot brain] you said {user_text!r} -> {raw} -> {action}")
    return apply(action, bot, datetime.now())
