"""Minimal client for any OpenAI-compatible chat endpoint (OpenRouter by default).

Settings come from the .env file at the repo root, shared by all the labs (copy .env.example).
"""
import os
import time
from pathlib import Path

import requests

# The repo root's .env, wherever the app runs from. Variables already set in the shell win.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
try:
    from dotenv import load_dotenv

    load_dotenv(ENV_FILE)
except ImportError:
    pass


def config():
    cfg = {
        "api_key": os.environ.get("LAB_API_KEY", ""),
        "base_url": os.environ.get("LAB_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"),
        "model": os.environ.get("LAB_MODEL", ""),
        "zdr": os.environ.get("LAB_ZDR", "true").lower() == "true",
    }
    missing = [k for k in ("api_key", "model") if not cfg[k]]
    if missing:
        raise RuntimeError(f"Missing settings in .env (repo root): {', '.join('LAB_' + m.upper() for m in missing)}")
    return cfg


def chat(messages, tools=None, temperature=0.3, max_tokens=700, retries=3):
    """Send one request. Returns the assistant message dict (may contain tool_calls)."""
    cfg = config()
    body = {"model": cfg["model"], "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    if "openrouter.ai" in cfg["base_url"]:
        provider = {"require_parameters": bool(tools)}
        if cfg["zdr"]:
            provider["zdr"] = True
        body["provider"] = provider

    for attempt in range(retries + 1):
        resp = requests.post(f"{cfg['base_url']}/chat/completions", json=body, timeout=120,
                             headers={"Authorization": f"Bearer {cfg['api_key']}"})
        if resp.status_code == 429 and attempt < retries:
            time.sleep(2 ** attempt)
            continue
        break
    if resp.status_code != 200:
        raise RuntimeError(f"Model call failed: HTTP {resp.status_code}: {resp.text[:300]}")
    return resp.json()["choices"][0]["message"]
