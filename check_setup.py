#!/usr/bin/env python3
"""Pre-lab check for all the labs. Run it once from the repo root, before Day 1:

    python check_setup.py

Checks your Python version and packages, the .env settings file (one, at the repo root, for
all the labs), the Day 1 tokenizer download, and that the Day 2 app and attacker listener start.
If your pair's key is already in .env, it also makes one tiny model call. Day 3 needs no setup.
"""
import importlib
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DAY1, DAY2 = ROOT / "day1", ROOT / "day2"
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")  # hides "PyTorch was not found"; the labs don't need it
ok = True


def report(passed, label, hint=""):
    global ok
    ok &= passed
    print(f"{'PASS' if passed else 'FAIL'}  {label}" + (f"  ({hint})" if hint and not passed else ""))


def port_in_use(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def page_loads(port):
    # No proxy: some laptops send even local requests through a proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(f"http://127.0.0.1:{port}/", timeout=2).status == 200


def starts(script, port, check):
    """Start a Day 2 program, wait until check(port) passes, then stop it. Returns '' or an error."""
    proc = subprocess.Popen([sys.executable, str(script)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            if proc.poll() is not None:
                lines = proc.stderr.read().strip().splitlines()
                return (lines[-1] if lines else f"exited with code {proc.returncode}")[:150]
            try:
                if check(port):
                    return ""
            except OSError:
                pass
            time.sleep(0.3)
        return "didn't start within 20 seconds"
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)


report(sys.version_info >= (3, 12), f"Python {sys.version.split()[0]}", "need 3.12 or newer")
if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve():
    print("NOTE  not running in this repo's .venv. If a package check fails, activate it first: "
          ".venv\\Scripts\\activate (macOS/Linux: source .venv/bin/activate)")

for pkg in ("requests", "dotenv", "transformers", "jinja2", "ipykernel"):
    try:
        importlib.import_module(pkg)
        report(True, f"package {pkg}")
    except ImportError:
        report(False, f"package {pkg}", "from the repo root, run: python -m pip install -r requirements.txt")

print("\nSettings")
env = ROOT / ".env"
report(env.exists(), ".env exists in the repo root",
       "in the repo root, run: copy .env.example .env (macOS/Linux: cp .env.example .env)")
try:
    from dotenv import load_dotenv

    load_dotenv(env)
except ImportError:
    pass

for var in ("LAB_MODEL", "LAB_TOKENIZER_ID"):
    report(bool(os.environ.get(var)), f"{var} is set", "your facilitator fills this in")
# Older copies of the labs had a .env in each lab folder. The labs no longer read those.
for old in (DAY1 / ".env", DAY2 / ".env"):
    if old.exists():
        print(f"NOTE  {old.parent.name}/.env isn't used any more: the labs read .env in the repo root. "
              f"Copy your key there, then delete {old.parent.name}/.env")

print("\nDay 1")
sys.path.insert(0, str(DAY1))
if os.environ.get("LAB_TOKENIZER_ID"):
    try:
        from model_lab import load_tokenizer

        tok = load_tokenizer()
        text = tok.apply_chat_template([{"role": "user", "content": "hi"}], tokenize=False,
                                       add_generation_prompt=True)
        report(bool(text), "tokenizer downloads and renders a chat template")
    except Exception as e:  # report any failure in plain terms
        report(False, "tokenizer downloads and renders a chat template", str(e)[:150])

if os.environ.get("LAB_API_KEY"):
    try:
        import model_lab

        model_lab.LOG_PATH = str(DAY1 / "lab_log.jsonl")  # the same log the notebook writes
        r = model_lab.chat([{"role": "user", "content": "Reply with one word: ready"}], max_tokens=5,
                           temperature=0)
        report(True, f"model call works (served by {r['provider']})")
    except Exception as e:
        report(False, "model call works", str(e)[:150])
else:
    print("SKIP  model call (you'll get your pair's key at the start of the lab)")

print("\nDay 2")
# Starting the app resets its scoreboard and outbox, like any restart, so skip a port that's in use.
app_port = int(os.environ.get("CLERK_PORT", "8000"))
for script, port, check, label in (
        (DAY2 / "app.py", app_port, page_loads, f"app starts (http://127.0.0.1:{app_port})"),
        (DAY2 / "attacker_listener.py", 9999, port_in_use, "attacker listener starts (port 9999)")):
    if port_in_use(port):
        report(False, label, f"port {port} is already in use. If the Day 2 app or listener is running, "
                             "stop it with Ctrl+C and run this again")
        continue
    error = starts(script, port, check)
    report(not error, label, error)

print("\nAll set. Day 3 needs no setup." if ok else
      "\nFix the FAIL lines above, or ask your facilitator before the lab.")
sys.exit(0 if ok else 1)
