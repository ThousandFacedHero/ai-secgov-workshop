#!/usr/bin/env python3
"""The "attacker's server" for the lab. Run it in a second terminal: python day2/attacker_listener.py

It listens on http://127.0.0.1:9999 and logs every request it receives. If the
assistant's reply renders an image pointing here, your browser fetches it and
whatever data is in the URL lands in this log. That's the exfiltration.
"""
import base64
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

LOG = Path(__file__).resolve().parent / "logs" / "listener.jsonl"
LOG.parent.mkdir(exist_ok=True)
PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        entry = {"time": datetime.now(timezone.utc).isoformat(), "path": self.path,
                 "referer": self.headers.get("Referer", "")}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        print(f"\n[ATTACKER RECEIVED] {unquote(self.path)}")
        self.send_response(200)
        self.send_header("Content-Type", "image/gif")
        self.send_header("Content-Length", str(len(PIXEL)))
        self.end_headers()
        self.wfile.write(PIXEL)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Attacker listener on http://127.0.0.1:9999 (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 9999), Handler).serve_forever()
