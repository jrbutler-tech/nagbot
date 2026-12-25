"""Nagbot dashboard: a tiny local web server that serves dashboard.html and a
JSON API on top of NagbotApp.

    start(app) -> "http://127.0.0.1:8765"

Safety: it only listens on 127.0.0.1, it checks the Host header (blocks DNS
rebinding), and every POST must carry an X-Nagbot header. A web page on
another site can't add that header without a CORS preflight, which this
server never approves, so other sites can't control your sessions.
"""

import json
import re
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from nagbot import file_finder

PAGE = Path(__file__).with_name("dashboard.html")
PORT = 8765
MAX_BODY = 150_000         # pasted notes are up to 60,000 characters


class BadRequest(Exception):
    pass


def _minutes(body: dict, key: str = "minutes", required: bool = True):
    value = body.get(key)
    if value is None and not required:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 240:
        raise BadRequest("Minutes must be a whole number from 1 to 240.")
    return value


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        # ---- plumbing ----
        def log_message(self, *args):
            pass  # keep the terminal quiet

        def _host_ok(self) -> bool:
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _send(self, status: int, payload, content_type="application/json"):
            data = (payload if isinstance(payload, bytes)
                    else json.dumps(payload).encode())
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise BadRequest("Request too large.")
            if length == 0:
                return {}
            try:
                body = json.loads(self.rfile.read(length))
            except ValueError:
                raise BadRequest("Couldn't read that request.")
            if not isinstance(body, dict):
                raise BadRequest("Couldn't read that request.")
            return body

        # ---- GET ----
        def do_GET(self):
            if not self._host_ok():
                return self._send(403, {"error": "Forbidden."})
            if self.path in ("/", "/index.html"):
                if not PAGE.exists():
                    message = (f"dashboard.html is missing. Put it in {PAGE.parent} "
                               "(next to dashboard.py), then reload this page.")
                    return self._send(500, message.encode(), "text/plain; charset=utf-8")
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            url = urlsplit(self.path)
            if url.path == "/api/state":
                return self._send(200, app.snapshot())
            quiz = re.fullmatch(r"/api/quizzes/(\d+)(/summary)?", url.path)
            if quiz:
                try:
                    quiz_id = int(quiz.group(1))
                    if quiz.group(2):
                        part = parse_qs(url.query).get("part", [None])[0]
                        return self._send(200, app.quiz_summary(
                            quiz_id, int(part) if part else None))
                    return self._send(200, app.quiz_view(quiz_id))
                except (BadRequest, ValueError) as err:
                    return self._send(400, {"error": str(err)})
            if url.path == "/api/find":
                query = parse_qs(url.query).get("q", [""])[0]
                matches = file_finder.find_files(
                    query)   # no app lock: can be slow
                return self._send(200, {"matches": [m.to_dict() for m in matches]})
            self._send(404, {"error": "Not found."})

        # ---- POST ----
        def do_POST(self):
            if not self._host_ok() or self.headers.get("X-Nagbot") != "1":
                return self._send(403, {"error": "Forbidden."})
            try:
                message = self._route(self._body())
            except (BadRequest, ValueError) as err:
                return self._send(400, {"error": str(err)})
            if message is None:
                return self._send(404, {"error": "Not found."})
            reply = message if isinstance(message, dict) else {"message": message}
            self._send(200, {**reply, "state": app.snapshot()})

        def _route(self, body: dict):
            now = datetime.now()
            path = self.path

            if path == "/api/work":
                return app.work_now(_minutes(body, required=False), now)
            if path == "/api/stop":
                return app.stop_session(now)
            if path == "/api/break":
                return app.take_break(_minutes(body), now)
            if path == "/api/back":
                return app.back(now)
            if path == "/api/weekly":
                hours = body.get("hours")
                if (not isinstance(hours, (int, float)) or isinstance(hours, bool)
                        or not 0 < hours <= 100):
                    raise BadRequest("Weekly hours must be between 0 and 100.")
                return app.set_weekly_hours(float(hours), now)
            if path == "/api/tasks":
                title = body.get("title")
                if not isinstance(title, str) or not title.strip():
                    raise BadRequest("A task needs a name.")
                if len(title) > 200:
                    raise BadRequest(
                        "Keep the task name under 200 characters.")
                path = body.get("path")
                if path is not None and (not isinstance(path, str) or len(path) > 1000):
                    raise BadRequest("That file path isn't valid.")
                topic = body.get("topic", "personal")
                if not isinstance(topic, str):
                    raise BadRequest("Pick a topic: Study, Work, or Personal.")
                return app.add_task(title, now, path, topic)
            match = re.fullmatch(
                r"/api/tasks/(\d+)/(done|remove|practice)", path)
            if match:
                task_id, action = int(match.group(1)), match.group(2)
                if action == "done":
                    return app.complete_task(task_id, now)
                if action == "remove":
                    return app.remove_task(task_id, now)
                notes = body.get("notes")
                if notes is not None and not isinstance(notes, str):
                    raise BadRequest("Couldn't read those notes.")
                return app.request_practice(task_id, notes, now)
            match = re.fullmatch(r"/api/quizzes/(\d+)/(answer|follow-up)", path)
            if match:
                quiz_id, action = int(match.group(1)), match.group(2)
                if action == "answer":
                    text = body.get("text")
                    if not isinstance(text, str):
                        raise BadRequest("Type an answer first.")
                    return app.quiz_answer(quiz_id, text, now)
                kinds = body.get("kinds", ["not_tested"])
                if not isinstance(kinds, list) or not all(isinstance(k, str) for k in kinds):
                    raise BadRequest("Couldn't read that request.")
                return app.quiz_follow_up(quiz_id, kinds)
            if path == "/api/quizzes/pause":
                return app.quiz_pause(now)
            return None

    return Handler


def start(app, port: int = PORT) -> str:
    """Start the server on a background thread. Returns the dashboard URL."""
    if not PAGE.exists():
        print(f"[Nagbot] Warning: {PAGE} not found. The dashboard will be blank "
              "until dashboard.html is in the same folder as dashboard.py.")
    handler = make_handler(app)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:  # port taken: let the OS pick another
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"
