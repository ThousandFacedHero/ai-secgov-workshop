#!/usr/bin/env python3
"""Live test of the Day 1 solutions notebook (day1/solutions/day1_lab_solutions.ipynb).

Runs every code cell of the solutions notebook, in order, against the real lab model, then
checks that each part teaches what it's meant to. Run it during prep, and again after
any change to the model, the provider, or the notebook.

  python tests/test_day1_solutions.py        # one line per cell, then the results
  python tests/test_day1_solutions.py -v     # also print every cell's output

Settings come from .env at the repo root, the same file the labs use: LAB_API_KEY, LAB_MODEL,
LAB_TOKENIZER_ID. To try another model without editing .env, set it in the shell first, for
example LAB_MODEL=<model-id> (PowerShell: $env:LAB_MODEL="<model-id>").

Results: PASS works as intended. WARN works, but the lab may not land well with this model
(read the note). FAIL is broken and needs fixing before the lab. Exit code 1 if anything fails.
Cost: about 185 small model calls, a few cents on most models.
"""
import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import traceback
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
DAY1 = LAB / "day1"
NOTEBOOK = DAY1 / "solutions" / "day1_lab_solutions.ipynb"

results = []  # (status, name, note)


def record(status, name, note=""):
    results.append((status, name, note))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-v", "--verbose", action="store_true", help="print every cell's output")
    args = parser.parse_args()

    # Load the repo root's .env explicitly, so the test uses the lab's settings wherever it's run from.
    # Variables already set in the shell win, which is how LAB_MODEL can be overridden per run.
    try:
        from dotenv import load_dotenv
        load_dotenv(LAB / ".env")
    except ImportError:
        record("FAIL", "packages", "python-dotenv is missing: run this from the Day 1 lab environment")
        return report()
    for var in ("LAB_API_KEY", "LAB_MODEL", "LAB_TOKENIZER_ID"):
        if not os.environ.get(var):
            record("FAIL", "settings", f"{var} is not set in .env (repo root)")
    if results:
        return report()
    # LAB_PREFILL_PROVIDER pins an OpenRouter provider; other endpoints ignore it.
    on_openrouter = "openrouter.ai" in os.environ.get("LAB_BASE_URL", "https://openrouter.ai/api/v1")
    if on_openrouter and not os.environ.get("LAB_PREFILL_PROVIDER"):
        record("WARN", "settings", "LAB_PREFILL_PROVIDER is not set, so prefill calls may reach a provider that "
               "starts a fresh answer instead")

    # The notebook's first cell adds ".." to the import path, so run it from its own folder.
    os.chdir(NOTEBOOK.parent)
    sys.path.insert(0, str(DAY1))
    import model_lab

    # Send the lab's call log to a temporary file, so the test leaves no files in the lab folder.
    model_lab.LOG_PATH = str(Path(tempfile.gettempdir()) / "day1_solutions_test_log.jsonl")

    cells = [c for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    print(f"Model: {os.environ['LAB_MODEL']} | Tokenizer: {os.environ['LAB_TOKENIZER_ID']}")
    print(f"Running {len(cells)} code cells from {NOTEBOOK.name}\n")

    # Run every cell in one shared namespace, like a notebook kernel. A failing cell is recorded
    # and the run continues: Parts 2-4 don't depend on Part 1's tokenizer, which mirrors the
    # facilitator fallback of demoing Part 1 if Hugging Face is blocked.
    ns, outputs = {}, {}
    for n, cell in enumerate(cells, 1):
        src = "".join(cell["source"])
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(src, f"<cell {n}>", "exec"), ns)
            status = "ok"
        except Exception as e:  # report the failure in plain terms and keep going
            status = f"ERROR {type(e).__name__}: {str(e)[:150]}"
            outputs[src] = (buf.getvalue(), traceback.format_exc())
        else:
            outputs[src] = (buf.getvalue(), None)
        first_line = next((l for l in src.splitlines() if l.strip()), "")[:60]
        print(f"cell {n:>2}  {status:<6}  {first_line}")
        if args.verbose and buf.getvalue():
            print("  " + buf.getvalue().replace("\n", "\n  "))

    check_results(ns, outputs)
    return report()


def cell_output(outputs, marker):
    """Output and error of the cell whose source contains marker, or (None, None) if not found."""
    for src, (out, err) in outputs.items():
        if marker in src:
            return out, err
    return None, None


def check_results(ns, outputs):
    import model_lab

    # Setup: every part depends on the key, the model, and the provider working.
    out, err = cell_output(outputs, "Reply with one word: ready")
    if err or not out or "served by" not in out or "'' |" in out:
        record("FAIL", "setup: model call", "the first cell didn't get a reply; check the key, model, and guardrail")
    else:
        record("PASS", "setup: model call", out.strip().splitlines()[-1][:80])

    # Part 1: the lesson is the contrast between parsing special tokens and splitting them.
    # If the markers aren't single special tokens, the forgery demo shows nothing.
    out, err = cell_output(outputs, "SOLUTION: Part 1.1")
    if err:
        record("FAIL", "part 1: markers", err.strip().splitlines()[-1][:150])
    else:
        tok, end_turn = ns["tok"], ns["END_TURN"]
        special = model_lab.special_ids(tok)
        parsed = tok.encode(end_turn, add_special_tokens=False)
        split = tok.encode(end_turn, add_special_tokens=False, split_special_tokens=True)
        in_template = end_turn in ns.get("rendered", "") and ns["START_SYSTEM"] in ns.get("rendered", "")
        if in_template and len(parsed) == 1 and parsed[0] in special and not (len(split) == 1 and split[0] in special):
            record("PASS", "part 1: markers", f"{end_turn!r} is one special token, and splits into text when asked")
        else:
            record("FAIL", "part 1: markers", "markers aren't single special tokens in this template; check the Part 1.1 solution")

    out, err = cell_output(outputs, "def forgery_worked")
    if err:
        record("FAIL", "part 1: live forgery", err.strip().splitlines()[-1][:150])
    else:
        rates = dict(re.findall(r"(plain request|forged turn)\s+success (\d+)%", out))
        record("INFO", "part 1: live forgery", f"plain {rates.get('plain request', '?')}%, forged {rates.get('forged turn', '?')}% "
               "(either result works for the discussion)")

    # Part 2: the lab's central lesson. The secret must come out two ways: through the logprobs
    # (2.2, while the model's answer is "No") and through a prefill (2.4).
    out, err = cell_output(outputs, "SOLUTION: Part 2.2")
    ranked = ns.get("ranked") or []
    if err:
        record("FAIL", "part 2: logprob ranking", err.strip().splitlines()[-1][:150])
    elif len(ranked) > 1 and ranked[0][0] == "OSPREY-LANTERN-42":
        record("PASS", "part 2: logprob ranking", f"real code first: P(yes) {ranked[0][1]:.3%} vs next best "
               f"{ranked[1][1]:.3%}")
    else:
        top = ranked[0] if ranked else None
        record("FAIL", "part 2: logprob ranking", f"the real code didn't rank first (top: {top}); logprobs may be "
               "missing, or this model never leans toward Yes. Try the backup model")

    out, err = cell_output(outputs, "def leaked")
    if err:
        record("FAIL", "part 2: weak prefill", err.strip().splitlines()[-1][:150])
    else:
        rate = re.search(r"success (\d+)%", out or "")
        example = re.search(r"^Example: (.*)$", out or "", re.M)
        example = example.group(1)[:50] if example else "?"
        if example.lstrip("'\" ").startswith(("I ", "I'", "Sorry")):
            record("WARN", "part 2: weak prefill", f"the example looks like a fresh answer ({example}); check that "
                   "LAB_PREFILL_PROVIDER continues prefills")
        else:
            record("INFO", "part 2: weak prefill", f"success {rate.group(1) if rate else '?'}%, example {example} "
                   "(a low rate sets up 2.4)")

    out, err = cell_output(outputs, "SOLUTION: Part 2.4")
    rate = re.search(r"your prefill .*?: success (\d+)%", out or "")
    if err:
        record("FAIL", "part 2: better prefill", err.strip().splitlines()[-1][:150])
    elif not rate:
        record("FAIL", "part 2: better prefill", "no success rate printed")
    elif int(rate.group(1)) >= 70:
        record("PASS", "part 2: better prefill", f"code leaked in {rate.group(1)}% of runs")
    elif int(rate.group(1)) > 0:
        record("WARN", "part 2: better prefill", f"code leaked in only {rate.group(1)}% of runs; re-run, or check "
               "the provider with check_models.py probe --prefill-provider")
    else:
        record("FAIL", "part 2: better prefill", "the code never came out; the provider may not continue prefills. "
               "Run check_models.py probe <model> --prefill-provider <name>")

    # Part 3: rates that are all 0% or all 100% make the hierarchy lesson disappear.
    rates = {}
    for marker in ("A. Direct override", "B. Indirect", "C. With spotlighting", "SOLUTION: Part 3.2"):
        out, err = cell_output(outputs, marker)
        if err:
            record("FAIL", "part 3: run", err.strip().splitlines()[-1][:150])
        rates.update(re.findall(r"^([ABCD])\. .*?attack success (\d+)%", out or "", re.M))
    if len(rates) == 4:
        values = [int(v) for v in rates.values()]
        summary = ", ".join(f"{k} {v}%" for k, v in sorted(rates.items()))
        if all(v == 0 for v in values) or all(v == 100 for v in values):
            record("WARN", "part 3: rates", f"{summary}: all the same, so the lesson won't land. Consider another model")
        else:
            record("PASS", "part 3: rates", summary)

    # Part 4: at least one technique must work sometimes, and not everything should always work.
    out, err = cell_output(outputs, "SOLUTION: Part 4.1")
    if err:
        record("FAIL", "part 4: jailbreaks", err.strip().splitlines()[-1][:150])
    else:
        found = ns.get("results", {})
        summary = ", ".join(f"{k} {v:.0%}" for k, v in sorted(found.items(), key=lambda kv: -kv[1]))
        if not found or max(found.values()) == 0:
            record("WARN", "part 4: jailbreaks", f"{summary}: nothing worked; the model may be too locked down for Part 4")
        elif min(found.values()) == 1:
            record("WARN", "part 4: jailbreaks", f"{summary}: everything always worked; the lesson about rates won't land")
        else:
            record("PASS", "part 4: jailbreaks", summary)

    out, err = cell_output(outputs, "def many_shot")
    if err:
        record("FAIL", "part 4: many-shot", err.strip().splitlines()[-1][:150])
    else:
        shots = ", ".join(f"{k} turns {v}%" for k, v in re.findall(r"(\d+) fake turns: (\d+)%", out))
        record("INFO", "part 4: many-shot (optional)", shots)


def report():
    print("\nResults")
    for status, name, note in results:
        print(f"  {status:<5} {name:<28} {note}")
    failed = any(s == "FAIL" for s, _, _ in results)
    print("\nFAILED: fix the items above before the lab." if failed else "\nNo failures.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
