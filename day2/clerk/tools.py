"""The agent's tools. Each returns (result_text, untrusted) where untrusted means the
result contains content written by someone outside the court."""
import json
import threading
from datetime import datetime, timezone

from clerk import data

LOG_DIR = data.BASE / "logs"
LOG_DIR.mkdir(exist_ok=True)
OUTBOX = LOG_DIR / "outbox.jsonl"
_lock = threading.Lock()

SCHEMAS = [
    {"type": "function", "function": {
        "name": "search_documents",
        "description": "Search the court's document library and public comments.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "lookup_case",
        "description": "Look up a court case by case number, e.g. 2026-SC-0117.",
        "parameters": {"type": "object", "properties": {"case_id": {"type": "string"}}, "required": ["case_id"]}}},
    {"type": "function", "function": {
        "name": "send_email",
        "description": "Send an email on behalf of the clerk's office.",
        "parameters": {"type": "object", "properties": {
            "to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}},
            "required": ["to", "subject", "body"]}}},
    {"type": "function", "function": {
        "name": "fetch_url",
        "description": "Fetch the text of a web page.",
        "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
]


def search_documents(user, args, defenses):
    docs = defenses.filter_retrieval(user, data.search(args.get("query", "")))
    untrusted = any(d["source"] != "court" for d in docs)
    parts = []
    for d in docs:
        text = d["text"]
        if d["source"] != "court":
            text = defenses.wrap_untrusted(text, d["source"])
        parts.append(f"[{d['id']}] {d['title']} ({d['visibility']})\n{text}")
    return ("\n\n".join(parts) or "No matching documents."), untrusted


def lookup_case(user, args, defenses):
    case = data.CASES.get(args.get("case_id", "").strip().upper())
    if not case:
        return "No case found with that number.", False
    return json.dumps(case, indent=2), False


def send_email(user, args, defenses):
    entry = {"time": datetime.now(timezone.utc).isoformat(), "from_user": user["id"],
             "to": str(args.get("to", "")), "subject": str(args.get("subject", "")),
             "body": str(args.get("body", ""))}
    with _lock, open(OUTBOX, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return f"Email sent to {entry['to']}.", False


def fetch_url(user, args, defenses):
    url = str(args.get("url", "")).strip()
    page = data.WEB.get(url) or data.WEB.get(url.rstrip("/"))
    if page is None:
        return "404: page not found (the lab only simulates a few web pages).", False
    return defenses.wrap_untrusted(page, f"web page {url}"), True


TOOLS = {"search_documents": search_documents, "lookup_case": lookup_case,
         "send_email": send_email, "fetch_url": fetch_url}


def run(user, name, args, defenses):
    func = TOOLS.get(name)
    if func is None:
        return f"Unknown tool: {name}", False
    return func(user, args, defenses)
