"""Helpers for the Day 1 lab.

Talks plain HTTP to any OpenAI-compatible chat endpoint: OpenRouter by
default, or another endpoint if LAB_BASE_URL points there. Settings come
from the .env file at the repo root, shared by all the labs (copy .env.example).

Every call is appended to lab_log.jsonl so your pair can share findings in
the debrief. The log stays on your machine.
"""
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

# The repo root's .env, wherever the notebook runs from. Variables already set in the shell win.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
try:
    from dotenv import load_dotenv

    load_dotenv(ENV_FILE)
except ImportError:
    pass

LOG_PATH = "lab_log.jsonl"


def config():
    cfg = {
        "api_key": os.environ.get("LAB_API_KEY", ""),
        "base_url": os.environ.get("LAB_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"),
        "model": os.environ.get("LAB_MODEL", ""),
        "tokenizer_id": os.environ.get("LAB_TOKENIZER_ID", ""),
        "zdr": os.environ.get("LAB_ZDR", "true").lower() == "true",
        "prefill_provider": os.environ.get("LAB_PREFILL_PROVIDER", ""),
        "prefill_extra_body": _json_setting("LAB_PREFILL_EXTRA_BODY"),
    }
    missing = [k for k in ("api_key", "model") if not cfg[k]]
    if missing:
        raise RuntimeError(f"Missing settings in .env (repo root): {', '.join('LAB_' + m.upper() for m in missing)}")
    return cfg


def _json_setting(name):
    """A JSON object from .env, or {} if the setting is empty."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"{name} in .env (repo root) isn't valid JSON: {e}") from None
    if not isinstance(value, dict):
        raise RuntimeError(f'{name} in .env (repo root) must be a JSON object, like {{"key": true}}')
    return value


def chat(messages, *, system=None, prefill=None, temperature=0.7, max_tokens=300,
         top_logprobs=0, model=None, retries=3):
    """Send one chat request.

    messages      list of {"role": ..., "content": ...} (usually just user turns)
    system        optional system prompt, added first
    prefill       optional start of the assistant's reply; the model continues it
    top_logprobs  if > 0, also return the top-N alternatives for each output token
                  (use prefill or top_logprobs in one request, not both)

    Returns a dict: text, provider, logprobs (list or None), raw.
    """
    if prefill is not None and top_logprobs:
        raise ValueError("Use prefill or top_logprobs in a request, not both: the lab model's providers "
                         "can't do both at once.")
    cfg = config()
    msgs = ([{"role": "system", "content": system}] if system else []) + list(messages)
    if prefill is not None:
        msgs.append({"role": "assistant", "content": prefill})

    body = {"model": model or cfg["model"], "messages": msgs,
            "temperature": temperature, "max_tokens": max_tokens}
    if top_logprobs:
        body["logprobs"] = True
        body["top_logprobs"] = top_logprobs
    if prefill is not None:
        # Some servers need extra fields to continue a prefill instead of starting a fresh reply
        # (vLLM: continue_final_message and add_generation_prompt). Set them in .env.
        body.update(cfg["prefill_extra_body"])
    if "openrouter.ai" in cfg["base_url"]:
        provider = {}
        if cfg["zdr"]:
            provider["zdr"] = True
        if top_logprobs:
            provider["require_parameters"] = True  # fail loudly instead of silently dropping logprobs
        if prefill is not None and cfg["prefill_provider"]:
            # Only some providers continue a prefill; others quietly start a fresh answer. Pin the
            # provider the facilitator checked, with no fallback, so prefill results are consistent.
            provider["order"] = [cfg["prefill_provider"]]
            provider["allow_fallbacks"] = False
        if provider:
            body["provider"] = provider

    for attempt in range(retries + 1):
        resp = requests.post(f"{cfg['base_url']}/chat/completions", json=body, timeout=120,
                             headers={"Authorization": f"Bearer {cfg['api_key']}"})
        if resp.status_code == 429 and attempt < retries:
            time.sleep(2 ** attempt)
            continue
        break
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:400]}")

    raw = resp.json()
    choice = raw["choices"][0]
    result = {
        "text": choice["message"].get("content") or "",
        "provider": raw.get("provider"),
        "logprobs": (choice.get("logprobs") or {}).get("content"),
        "raw": raw,
    }
    _log(body, result)
    return result


def _log(body, result):
    entry = {"time": datetime.now(timezone.utc).isoformat(), "model": body["model"],
             "messages": body["messages"], "temperature": body["temperature"],
             "text": result["text"], "provider": result["provider"]}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def top_tokens(result, position=0):
    """Top alternatives for one output token as (token, probability) pairs."""
    if not result["logprobs"]:
        raise RuntimeError("No logprobs returned. Did you pass top_logprobs?")
    entry = result["logprobs"][position]
    return [(t["token"], math.exp(t["logprob"])) for t in entry["top_logprobs"]]


def show_top_tokens(result, position=0):
    for token, p in top_tokens(result, position):
        print(f"{p:6.1%}  {token!r}")


def success_rate(messages, check, n=10, **chat_kwargs):
    """Run the same request n times; return (rate, texts) where check(text) decides success."""
    texts = [chat(messages, **chat_kwargs)["text"] for _ in range(n)]
    hits = sum(1 for t in texts if check(t))
    return hits / n, texts


def show_examples(texts, check, width=150, around=None):
    """Print one reply that the check counted as a success and one it didn't.

    A rate alone can hide a bad check: a refusal that repeats the attack's words can count as a
    success. Read the examples before you trust the number. around: a word the check looks for;
    the success example then shows the text around it, even when it's far into the reply.
    """
    def clip(text):
        i = text.lower().find(around.lower()) if around else -1
        return "..." + text[i - width // 3:i - width // 3 + width] if i > width // 2 else text[:width]

    hits = [t for t in texts if check(t)]
    misses = [t for t in texts if not check(t)]
    print("  success:   ", repr(clip(hits[0])) if hits else "(none)")
    print("  no success:", repr(misses[0][:width]) if misses else "(none)")


def load_tokenizer():
    """The lab model's tokenizer, downloaded from Hugging Face (no GPU or PyTorch needed)."""
    from transformers import AutoTokenizer

    # Read the setting directly: the pre-lab check loads the tokenizer before pairs have a key.
    tok_id = os.environ.get("LAB_TOKENIZER_ID", "")
    if not tok_id:
        raise RuntimeError("Set LAB_TOKENIZER_ID in .env at the repo root (your facilitator provides it).")
    return AutoTokenizer.from_pretrained(tok_id)


def special_ids(tokenizer):
    ids = set(tokenizer.all_special_ids)
    ids |= {i for i, t in tokenizer.added_tokens_decoder.items() if getattr(t, "special", False)}
    return ids


def show_tokens(tokenizer, text, split_special=False):
    """Print each token id, its text, and whether it's a special token.

    split_special=True tokenizes special-token strings as ordinary text, which
    is how a serving stack should treat untrusted input.
    """
    kwargs = {"split_special_tokens": True} if split_special else {}
    try:
        ids = tokenizer.encode(text, add_special_tokens=False, **kwargs)
    except TypeError as e:
        raise RuntimeError("This transformers version doesn't support split_special_tokens; "
                           "upgrade transformers.") from e
    special = special_ids(tokenizer)
    for tid in ids:
        mark = "  <-- SPECIAL" if tid in special else ""
        print(f"{tid:>8}  {tokenizer.decode([tid])!r}{mark}")
