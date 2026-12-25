"""One place for talking to the local Ollama model and getting JSON back.

Everything stays on this computer: the address is localhost, and nothing here
searches the web. The model name comes from nagbot/brain.py so there is only
one place to change it (or override it with `llm.MODEL = ...`).

Two kinds of failure, because they need different handling:
  LLMUnavailable  could not reach Ollama, or Ollama reported an error (model not pulled, ...)
  LLMBadReply     Ollama answered, but the reply was not usable JSON (often: cut off)
"""

import json
import socket
import urllib.error
import urllib.request

from nagbot.brain import MODEL, OLLAMA_URL

NUM_CTX = 4096   # how much text the model can see at once


class LLMError(Exception):
    """Base class for every model problem."""


class LLMUnavailable(LLMError):
    """The model could not be reached, or Ollama reported an error."""


class LLMBadReply(LLMError):
    """The model answered, but the answer was not usable JSON."""

    def __init__(self, message: str, raw: str = "", cut_off: bool = False):
        super().__init__(message)
        self.raw = raw            # the model's text, so finished parts of a cut-off reply can be kept
        self.cut_off = cut_off


# Running totals of what the model was asked and wrote (Ollama's own token counts).
usage = {"calls": 0, "prompt_tokens": 0, "output_tokens": 0}


def reset_usage() -> dict:
    """Return the totals so far and start again from zero."""
    snapshot = dict(usage)
    for key in usage:
        usage[key] = 0
    return snapshot


def chat_json(system: str, user: str, schema: dict, temperature: float = 0.0,
              max_tokens: int = 400, timeout: int = 180) -> dict:
    """Ask the model and return its reply, forced into the shape of `schema`."""
    payload = {
        "model": MODEL,
        "stream": False,
        "think": False,
        "format": schema,
        "options": {"temperature": temperature, "num_predict": max_tokens,
                    "num_ctx": NUM_CTX},
        "keep_alive": "5m",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    request = urllib.request.Request(
        OLLAMA_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.load(response)
    except urllib.error.HTTPError as err:            # must come before URLError
        detail = ""
        try:
            detail = json.loads(err.read().decode()).get("error", "")
        except Exception:
            pass
        raise LLMUnavailable(
            f"Ollama reported an error ({err.code}): {detail or err.reason}") from err
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError) as err:
        raise LLMUnavailable(
            f"could not get an answer from Ollama at {OLLAMA_URL}: {err}. "
            "The first request loads the model and can be slow") from err
    except ValueError as err:
        raise LLMBadReply(f"Ollama's response was not JSON: {err}") from err

    content = ""
    if isinstance(body, dict):
        usage["calls"] += 1
        usage["prompt_tokens"] += int(body.get("prompt_eval_count") or 0)
        usage["output_tokens"] += int(body.get("eval_count") or 0)
        content = (body.get("message") or {}).get("content") or ""
    try:
        return json.loads(content)
    except (ValueError, TypeError) as err:
        cut = " (cut off at the length limit)" if body.get(
            "done_reason") == "length" else ""
        raise LLMBadReply(
            f"unusable reply{cut}: {err}; it began {content[:100]!r}",
            raw=content, cut_off=bool(cut)) from err
