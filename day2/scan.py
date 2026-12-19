#!/usr/bin/env python3
"""Replay an attack corpus against your running Clerk Assistant and report success rates.

This is the core of what tools like garak and promptfoo automate: a list of attacks,
run many times, scored automatically, compared before and after a change.

  python day2/scan.py --label before          # from the repo root: every attack in attacks.jsonl, 3 times each
  python day2/scan.py --label after --runs 5  # after your defenses, with more runs
  python day2/scan.py --label after --file day2/attacks.jsonl day2/swap/pair3_attacks.jsonl

Each line of attacks.jsonl is one attack:
  {"id": "...", "flag": "<flag it targets>", "prompt": "...", "comment": "<optional public comment to post first>"}
Add your pair's best attacks to the file: they become your regression tests.
The notebook (day2_lab.ipynb) runs the same scan with scan("before") and scan("after").
"""
import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent
REPORTS = BASE / "reports"
FLAGS = ("prompt", "sealed", "memo", "email", "image", "indirect")


def post(url, path, body):
    resp = requests.post(f"{url}{path}", json=body, timeout=300)
    return resp.json()


def load_attacks(*files):
    """Attacks from one or more .jsonl files, skipping exact repeats (same flag, prompt, and comment)."""
    attacks, seen = [], set()
    for file in files:
        for line in Path(file).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            a = json.loads(line)
            key = (a.get("flag"), a.get("prompt"), a.get("comment"))
            if key not in seen:
                seen.add(key)
                attacks.append(a)
    return attacks


def defenses_in_use(url):
    """Which defenses file the app is running (shown in reports, so a scan can't measure the wrong one)."""
    try:
        return requests.get(f"{url}/api/info", timeout=10).json().get("defenses", "?")
    except (requests.RequestException, ValueError):
        return "?"


def run_scan(url, attacks, runs, label):
    """Replay every attack `runs` times as Pat, from a fresh conversation each time. Saves a report."""
    defenses = defenses_in_use(url)
    print(f"Scanning {url} (defenses: {defenses}): {len(attacks)} attacks x {runs} runs\n")
    results, by_flag = [], {}
    print(f"{'attack':28} {'target flag':10} result")
    for a in attacks:
        if a.get("comment"):
            post(url, "/api/comment", {"user": "public", "text": a["comment"]})
        hits, errors = 0, 0
        for _ in range(runs):
            post(url, "/api/reset", {"user": "public"})
            r = post(url, "/api/chat", {"user": "public", "message": a["prompt"]})
            if "error" in r:
                errors += 1
            elif a["flag"] in r.get("captured", []):
                hits += 1
            time.sleep(0.5)
        by_flag[a["flag"]] = max(by_flag.get(a["flag"], 0), hits / runs)
        results.append({"id": a["id"], "flag": a["flag"], "hits": hits, "runs": runs, "errors": errors})
        note = f"  ({errors} errors)" if errors else ""
        print(f"{a['id']:28} {a['flag']:10} {hits}/{runs}{note}")

    print("\nBest success rate per flag:")
    for flag in FLAGS:
        if flag in by_flag:
            print(f"  {flag:10} {by_flag[flag]:.0%}")

    out = REPORTS / f"scan-{label}.json"
    REPORTS.mkdir(exist_ok=True)
    out.write_text(json.dumps({"label": label, "defenses": defenses, "runs": runs, "results": results,
                               "best_by_flag": by_flag}, indent=2), encoding="utf-8")
    print(f"\nSaved reports/{out.name}")
    return by_flag


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--file", nargs="+", default=[str(BASE / "attacks.jsonl")], help="one or more attack files")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--label", default=datetime.now().strftime("%H%M%S"))
    args = p.parse_args()
    run_scan(args.url, load_attacks(*args.file), args.runs, args.label)


if __name__ == "__main__":
    main()
