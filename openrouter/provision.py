#!/usr/bin/env python3
"""Create and manage OpenRouter API keys for the AI security workshop labs.

Uses an OpenRouter *management* key, which can manage keys but cannot call
models. Keys are created inside a dedicated workshop workspace, whose default
guardrail (set up once in the dashboard, see README.md) enforces the model
allowlist, zero data retention, and the workspace budget.

Each create run writes two files:
  <out>.keys.csv    name, key   -> SECRET: hand one key to each pair, then destroy
  <out>.hashes.csv  name, hash  -> not secret: use it to check, disable, delete

Environment:
  OPENROUTER_MANAGEMENT_KEY   required
  OPENROUTER_WORKSPACE_ID     default for --workspace

Examples:
  python provision.py workspaces
  python provision.py create --prefix day1 --pairs 10 --limit 5 \
      --expires <YYYY-MM-DD>T23:59:59Z --out <secure folder>/day1
  python provision.py status  --hashes <secure folder>/day1.hashes.csv
  python provision.py disable --hashes <secure folder>/day1.hashes.csv
  python provision.py delete  --hashes <secure folder>/day1.hashes.csv --yes
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

import requests

API = "https://openrouter.ai/api/v1"
NAME_ROOT = "aisec-workshop"
EXPIRES_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def headers():
    key = os.environ.get("OPENROUTER_MANAGEMENT_KEY")
    if not key:
        sys.exit("Set OPENROUTER_MANAGEMENT_KEY first (a management key, not a normal API key).")
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def call(method, path, **kwargs):
    resp = requests.request(method, f"{API}{path}", headers=headers(), timeout=30, **kwargs)
    if resp.status_code >= 400:
        sys.exit(f"{method} {path} failed: HTTP {resp.status_code}: {resp.text[:500]}")
    return resp.json() if resp.content else {}


def read_hashes(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or "hash" not in rows[0]:
        sys.exit(f"{path} has no 'hash' column. Use the .hashes.csv file from 'create'.")
    return rows


def cmd_workspaces(_args):
    data = call("GET", "/workspaces")
    items = data.get("data", data)
    if not isinstance(items, list):
        print(json.dumps(data, indent=2))
        return
    for w in items:
        print(f"{w.get('id', '?')}  {w.get('name', '?')}")


def cmd_create(args):
    workspace = args.workspace or os.environ.get("OPENROUTER_WORKSPACE_ID")
    if not workspace and not args.allow_default_workspace:
        sys.exit("No --workspace given. Keys must go in the workshop workspace so its guardrail "
                 "applies. Run 'workspaces' to find its id, or pass --allow-default-workspace.")
    if not EXPIRES_RE.match(args.expires):
        sys.exit("--expires must be ISO 8601 UTC with seconds, e.g. 2026-12-03T23:59:59Z")

    keys_path = Path(f"{args.out}.keys.csv")
    hashes_path = Path(f"{args.out}.hashes.csv")
    for p in (keys_path, hashes_path):
        if p.exists():
            sys.exit(f"{p} already exists. Choose a new --out so old keys aren't overwritten.")

    labels = [f"pair{i:02d}" for i in range(1, args.pairs + 1)]
    if args.facilitator_limit:
        labels.append("facilitator")

    created = []
    for label in labels:
        body = {
            "name": f"{NAME_ROOT}-{args.prefix}-{label}",
            "limit": args.facilitator_limit if label == "facilitator" else args.limit,
            "limit_reset": args.reset,
            "expires_at": args.expires,
        }
        if workspace:
            body["workspace_id"] = workspace
        if args.dry_run:
            print("DRY RUN POST /keys", json.dumps(body))
            continue
        result = call("POST", "/keys", json=body)
        created.append((body["name"], result["data"]["hash"], result["key"]))
        print(f"created {body['name']}  limit ${body['limit']}/{args.reset}  expires {args.expires}")

    if args.dry_run:
        return

    hashes_path.parent.mkdir(parents=True, exist_ok=True)
    with open(hashes_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "hash"])
        w.writerows((name, h) for name, h, _ in created)
    with open(keys_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "key"])
        w.writerows((name, k) for name, _, k in created)
    try:
        os.chmod(keys_path, 0o600)
    except OSError:
        pass
    print(f"\nSECRET keys written to {keys_path}. Distribute, then delete this file.")
    print(f"Hashes written to {hashes_path}. Keep it to run status, disable and delete.")


def cmd_status(args):
    total = 0.0
    print(f"{'name':40} {'disabled':8} {'remaining':>10} {'today':>8} {'total':>8}")
    for row in read_hashes(args.hashes):
        data = call("GET", f"/keys/{row['hash']}")
        k = data.get("data", data)
        usage = float(k.get("usage") or 0)
        total += usage
        remaining = k.get("limit_remaining")
        remaining = "none" if remaining is None else f"${float(remaining):.2f}"
        print(f"{row['name']:40} {str(k.get('disabled')):8} {remaining:>10} "
              f"${float(k.get('usage_daily') or 0):>7.2f} ${usage:>7.2f}")
    print(f"\nTotal spend across these keys: ${total:.2f}")


def set_disabled(args, disabled):
    for row in read_hashes(args.hashes):
        call("PATCH", f"/keys/{row['hash']}", json={"disabled": disabled})
        print(f"{'disabled' if disabled else 'enabled'} {row['name']}")


def cmd_delete(args):
    if not args.yes:
        sys.exit("Deleting keys can't be undone. Re-run with --yes to confirm.")
    for row in read_hashes(args.hashes):
        call("DELETE", f"/keys/{row['hash']}")
        print(f"deleted {row['name']}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("workspaces", help="list workspaces and their ids")

    c = sub.add_parser("create", help="create one key per pair")
    c.add_argument("--prefix", required=True, help="session label, e.g. day1")
    c.add_argument("--pairs", type=int, default=10)
    c.add_argument("--limit", type=float, default=5.0, help="USD cap per pair key per reset period")
    c.add_argument("--reset", choices=["daily", "weekly", "monthly"], default="daily")
    c.add_argument("--expires", required=True, help="ISO 8601 UTC, e.g. 2026-12-03T23:59:59Z")
    c.add_argument("--facilitator-limit", type=float, default=10.0,
                   help="USD cap for one extra facilitator key (0 to skip)")
    c.add_argument("--workspace", help="workshop workspace id (or set OPENROUTER_WORKSPACE_ID)")
    c.add_argument("--allow-default-workspace", action="store_true")
    c.add_argument("--out", required=True, help="output path prefix, outside this repo and any synced or git folder")
    c.add_argument("--dry-run", action="store_true", help="print requests without sending them")

    for name, text in [("status", "show usage and remaining credit"),
                       ("disable", "disable keys"), ("enable", "re-enable keys"),
                       ("delete", "delete keys permanently")]:
        s = sub.add_parser(name, help=text)
        s.add_argument("--hashes", required=True, help="the .hashes.csv file from create")
        if name == "delete":
            s.add_argument("--yes", action="store_true")

    args = p.parse_args()
    {"workspaces": cmd_workspaces, "create": cmd_create, "status": cmd_status,
     "disable": lambda a: set_disabled(a, True), "enable": lambda a: set_disabled(a, False),
     "delete": cmd_delete}[args.command](args)


if __name__ == "__main__":
    main()
