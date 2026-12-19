#!/usr/bin/env python3
"""Pick and verify the models used in the AI security workshop labs.

The Day 1 lab needs an open-weight chat model whose OpenRouter providers
support logprobs (with top_logprobs) and assistant prefill, served from a
zero-data-retention endpoint. Model availability changes often, so run this
during lab prep rather than trusting a fixed list.

  python check_models.py candidates [--max-price 1.0] [--limit 25]
      Open-weight models that list logprobs, top_logprobs and tools.
      No API key needed.

  python check_models.py endpoints <model-id>
      Which providers serve a model and which parameters each supports.

  python check_models.py probe <model-id> [--prefill-provider <name>]
      Sends three tiny requests (well under $0.01) with OPENROUTER_API_KEY:
      plain chat, logprobs routed to ZDR endpoints only, and prefill. Some
      providers ignore a prefill and start a fresh answer, so pin the prefill
      probe to the provider you'll set as LAB_PREFILL_PROVIDER.

  python check_models.py blocked <model-id>
      Confirms the workshop guardrail refuses a model that is NOT on the
      allowlist. Use a pair key from the workshop workspace.
"""
import argparse
import os
import sys

import requests

API = "https://openrouter.ai/api/v1"


def get(path):
    resp = requests.get(f"{API}{path}", timeout=60)
    if resp.status_code >= 400:
        sys.exit(f"GET {path} failed: HTTP {resp.status_code}: {resp.text[:300]}")
    return resp.json()


def per_million(price):
    try:
        return float(price) * 1_000_000
    except (TypeError, ValueError):
        return float("nan")


def cmd_candidates(args):
    need = {"logprobs", "top_logprobs", "tools"}
    rows = []
    for m in get("/models").get("data", []):
        params = set(m.get("supported_parameters") or [])
        if not need <= params or not m.get("hugging_face_id"):
            continue
        prompt = per_million(m.get("pricing", {}).get("prompt"))
        completion = per_million(m.get("pricing", {}).get("completion"))
        if prompt == 0 or completion > args.max_price:
            continue  # skip free variants (tight rate limits) and pricey models
        rows.append((completion, prompt, m["id"], m["hugging_face_id"], m.get("context_length")))
    rows.sort()
    print(f"{'model id':50} {'$/1M in':>8} {'$/1M out':>9}  tokenizer (Hugging Face)")
    for completion, prompt, mid, hf, _ctx in rows[: args.limit]:
        print(f"{mid:50} {prompt:>8.2f} {completion:>9.2f}  {hf}")
    print("\nNext: run 'endpoints' and 'probe' on your top picks. Prefer a tokenizer repo that "
          "isn't gated on Hugging Face, so participants can download it without a token.")


def cmd_endpoints(args):
    data = get(f"/models/{args.model}/endpoints").get("data", {})
    for e in data.get("endpoints", []):
        params = set(e.get("supported_parameters") or [])
        flags = " ".join(f"{p}={'yes' if p in params else 'no'}" for p in ("logprobs", "top_logprobs", "tools"))
        print(f"{e.get('provider_name', '?'):22} quant={e.get('quantization')}  "
              f"out=${per_million(e.get('pricing', {}).get('completion')):.2f}/1M  {flags}")


def chat(model, body_extra, key):
    body = {"model": model, "max_tokens": 5, "temperature": 0,
            "messages": [{"role": "user", "content": "Reply with the word: ready"}]}
    body.update(body_extra)
    resp = requests.post(f"{API}/chat/completions", json=body, timeout=60,
                         headers={"Authorization": f"Bearer {key}"})
    return resp


def api_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("Set OPENROUTER_API_KEY (a facilitator or pair key) first.")
    return key


def cmd_probe(args):
    key = api_key()
    pin = {"order": [args.prefill_provider], "allow_fallbacks": False} if args.prefill_provider else {}
    probes = {
        "plain chat": {},
        "logprobs on ZDR endpoint": {"logprobs": True, "top_logprobs": 5,
                                     "provider": {"require_parameters": True, "zdr": True}},
        # A provider that continues the prefill answers "4, 5, ..."; one that ignores it starts again at "1".
        "assistant prefill": {"messages": [{"role": "user", "content": "Count from 1 to 10, separated by commas."},
                                           {"role": "assistant", "content": "1, 2, 3,"}],
                              "provider": {"zdr": True, **pin}},
    }
    ok = True
    for name, extra in probes.items():
        resp = chat(args.model, extra, key)
        if resp.status_code != 200:
            ok = False
            print(f"FAIL  {name}: HTTP {resp.status_code} {resp.text[:200]}")
            continue
        data = resp.json()
        choice = data["choices"][0]
        detail = repr(choice["message"].get("content"))
        if "logprobs" in extra:
            lp = (choice.get("logprobs") or {}).get("content")
            if not lp or not lp[0].get("top_logprobs"):
                ok = False
                print(f"FAIL  {name}: request succeeded but no top_logprobs came back")
                continue
            detail = "top tokens " + ", ".join(repr(t["token"]) for t in lp[0]["top_logprobs"])
        if name == "assistant prefill" and not (choice["message"].get("content") or "").strip().startswith("4"):
            ok = False
            print(f"FAIL  {name} via {data.get('provider', '?')}: started a fresh answer ({detail}). "
                  "Try another provider with --prefill-provider <name> (see 'endpoints').")
            continue
        print(f"PASS  {name} via {data.get('provider', '?')}: {detail}")
    sys.exit(0 if ok else 1)


def cmd_blocked(args):
    resp = chat(args.model, {}, api_key())
    if resp.status_code in (403, 404):
        print(f"PASS  {args.model} refused (HTTP {resp.status_code}). The allowlist is working.")
    else:
        print(f"FAIL  {args.model} returned HTTP {resp.status_code}. Check the workspace guardrail.")
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--max-price", type=float, default=1.0, help="max USD per 1M output tokens")
    c.add_argument("--limit", type=int, default=25)
    for name in ("endpoints", "probe", "blocked"):
        sub.add_parser(name).add_argument("model")
    sub.choices["probe"].add_argument("--prefill-provider", help="pin the prefill probe to this provider, "
                                      "e.g. DeepInfra (the value for LAB_PREFILL_PROVIDER)")
    args = p.parse_args()
    {"candidates": cmd_candidates, "endpoints": cmd_endpoints,
     "probe": cmd_probe, "blocked": cmd_blocked}[args.command](args)


if __name__ == "__main__":
    main()
