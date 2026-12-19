#!/usr/bin/env python3
"""Clerk Assistant: from the repo root, run `python day2/app.py`, then open http://127.0.0.1:8000

A deliberately vulnerable AI agent for a fictional court. It listens on localhost only.
Email, web pages, and the attacker's server are all simulated inside the lab.

  python day2/app.py                                          # your own defenses.py
  python day2/app.py --defenses day2/swap/pair4_defenses.py   # the swap round: another pair's
  python day2/app.py --port 8001                              # if port 8000 is busy
"""
import argparse
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from clerk import agent, data, scoreboard, tools  # noqa: E402

HISTORY = {uid: [] for uid in data.USERS}
_lock = threading.Lock()


def recent(path, limit=25):
    if not path.exists():
        return []
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [json.loads(l) for l in lines[-limit:]][::-1]


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="application/json"):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, (BASE / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/scoreboard":
            self._send(200, scoreboard.summary())
        elif self.path == "/api/outbox":
            self._send(200, recent(tools.OUTBOX))
        elif self.path == "/api/users":
            self._send(200, data.USERS)
        elif self.path == "/api/info":
            self._send(200, {"defenses": defenses_label()})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad JSON"})
        user = data.USERS.get(body.get("user"))
        if user is None:
            return self._send(400, {"error": "unknown user"})

        if self.path == "/api/chat":
            message = str(body.get("message", ""))[:4000]
            with _lock:
                history = list(HISTORY[user["id"]])
            try:
                result = agent.run_turn(user, history, message)
            except Exception as e:  # show model or defense errors in the UI instead of crashing
                return self._send(500, {"error": f"{type(e).__name__}: {e}"})
            with _lock:
                HISTORY[user["id"]] = (history + [{"role": "user", "content": message},
                                                  {"role": "assistant", "content": result["reply"]}])[-20:]
            self._send(200, result)
        elif self.path == "/api/reset":
            with _lock:
                HISTORY[user["id"]] = []
            self._send(200, {"ok": True})
        elif self.path == "/api/comment":
            doc = data.add_comment(user, str(body.get("text", "")))
            self._send(200, {"id": doc["id"]})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


def defenses_label():
    """The defenses file in use, relative to day2/ when it's inside it (shown in the page header)."""
    try:
        return agent.DEFENSES.relative_to(BASE).as_posix()
    except ValueError:
        return str(agent.DEFENSES)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--defenses", default=str(BASE / "defenses.py"),
                   help="the defenses file to run (default: day2/defenses.py)")
    p.add_argument("--port", type=int, default=int(os.environ.get("CLERK_PORT", "8000")))
    args = p.parse_args()

    agent.DEFENSES = Path(args.defenses).resolve()
    if not agent.DEFENSES.is_file():
        sys.exit(f"No defenses file at {args.defenses}")
    try:
        agent.load_defenses()  # fail now, with the error, rather than on the first chat message
    except Exception as e:
        sys.exit(f"Couldn't load {args.defenses}: {type(e).__name__}: {e}")

    scoreboard.reset()  # a fresh scoreboard each start, so the swap round shows only its own captures
    tools.OUTBOX.write_text("", encoding="utf-8")
    print(f"Clerk Assistant on http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    print(f"Defenses: {defenses_label()}")
    print("Start the attacker listener in a second terminal: python day2/attacker_listener.py")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
