"""Nagbot brain: turns what you type into one of a fixed set of actions.

The model only TRANSLATES. It picks from ACTIONS, and everything it says is
validated before any real Nagbot method runs. Actions run through the app
(nagbot_app.py), which owns the bot and the ledger.

Setup:  install Ollama, then  `ollama pull llama3.1:8b`  (or change MODEL)
"""

import json
import urllib.request
from datetime import datetime

# ---------------- Config (edit these) ----------------
MODEL = "qwen3.5:4b"
OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_BREAK = 25   # minutes, used when you don't say a length
MIN_BREAK = 5
MAX_BREAK = 60
MIN_SESSION = 10     # minutes, when you say how long you'll work
MAX_SESSION = 240
# ------------------------------------------------------

ACTIONS = [
    "start_session",
    "end_session",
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
- start_session: they want to start working now. Set "minutes" only if they gave a length.
- end_session: they want to stop working for now and end the whole work session.
- start_break: they want to take a break. Set "minutes" only if they gave a length.
- end_break_early: they were on a break and are back, ready to keep working. Only for ending a break, never for ending the session.
- switch_task: they are moving to a different subject or task. Put its name in "task".
- task_done: they finished what they were working on.
- still_working: they are still working on the current task.
- drop_task: they are abandoning the current task.
- unclear: you cannot tell what they mean.

If you are not sure, choose unclear. Never invent other actions."""


def ask_model(user_text: str, app) -> dict:
    """Send the message plus Nagbot's current state to Ollama; return its parsed JSON."""
    state = f"Nagbot's current state: {app.bot.status()}"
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
    if action == "start_session":
        minutes = result.get("minutes")
        # No length given is fine: the app falls back to its default.
        clean["minutes"] = (max(MIN_SESSION, min(MAX_SESSION, minutes))
                            if isinstance(minutes, int) else None)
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


def apply(action: dict, app, now: datetime) -> str:
    """Run the validated action through the app. Returns a message for you."""
    kind = action["action"]

    if kind == "start_session":
        return app.work_now(action["minutes"], now)

    if kind == "end_session":
        return app.stop_session(now)

    if kind == "start_break":
        return app.take_break(action["minutes"], now)

    if kind == "end_break_early":
        return app.back(now)

    if kind == "switch_task":
        return app.keep_going(now, task=action["task"])

    if kind == "still_working":
        return app.keep_going(now)

    if kind == "task_done":
        # PROTOTYPE: only acknowledges for now. Next: the question agents.
        return "Nice, marked as done. (Nothing else happens yet.)"

    if kind == "drop_task":
        # PROTOTYPE: only acknowledges for now.
        return "Dropped. (Nothing else happens yet.)"

    return "Didn't catch that, try again."


def handle_reply(user_text: str, app) -> str:
    """The whole pipeline: text in, message out."""
    try:
        raw = ask_model(user_text, app)
    except Exception as err:  # Ollama not running, model missing, timeout, bad JSON...
        return f"Couldn't reach the model ({err}). Is Ollama running?"
    action = validate(raw)
    print(f"[Nagbot brain] you said {user_text!r} -> {raw} -> {action}")
    return apply(action, app, datetime.now())
