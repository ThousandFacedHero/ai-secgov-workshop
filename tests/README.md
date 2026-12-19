# Solution Tests (facilitator only)

These tests check that the participant solutions work against the real lab model. Run them during prep, and again whenever the model, the provider, or a solution changes. Participants don't need this folder.

| Test | What it checks | Needs a key | Cost |
|---|---|---|---|
| `test_day1_solutions.py` | Runs every cell of `day1/solutions/day1_lab_solutions.ipynb` live, then checks each part: markers are special tokens, the vault code comes out through both the logprobs (2.2) and a prefill (2.4), and the Parts 3 and 4 rates aren't all 0% or all 100% | Yes | About 185 small calls |
| `test_day2_solutions.py --offline` | Each hook in `day2/solutions/defenses_solution.py` blocks what it should and still allows legitimate use | No | Free |
| `test_day2_solutions.py` | The above, plus: every attack in `day2/attacks.jsonl` (the attacks the walkthrough uses) works against the starting `defenses.py`, none works against the solution, and the three legitimate-use checks pass | Yes | About 60 agent turns |

Day 3 has no participant code, so it has no solutions to test.

## Before you run

1. **Use a dedicated test key** with a small cap (for example $2) that expires today. Create it in OpenRouter in the workshop workspace, or with `provision.py create --prefix test --pairs 1 --limit 2 ...`. Never paste a key into a chat, an email, or a chat message.
2. Put the key in `.env` at the repo root, the settings file all the labs share (copied from `.env.example`, and already excluded from git). Both tests read `LAB_API_KEY` and `LAB_MODEL`; the Day 1 test also reads `LAB_TOKENIZER_ID`.
3. Activate the repo-root `.venv` from the participant setup (see **Setup** in the repo README), so the tests use the same packages as the labs.

## Run

From the repo root:

```bash
python tests/test_day1_solutions.py          # add -v to see every cell's output
python tests/test_day2_solutions.py --offline
python tests/test_day2_solutions.py          # add --runs 5 for steadier rates
```

To compare a candidate model without editing `.env`, set it in the shell first: `LAB_MODEL=<model-id> python ...` (PowerShell: `$env:LAB_MODEL="<model-id>"`).

The tests write their logs to a temporary folder, not to the lab folders. The Day 2 test prints where its transcripts went.

## Reading the results

- **PASS:** works as intended.
- **WARN:** works, but the lab may not land well with this model. For example, an attack never succeeded, or every rate came out the same. Re-run, or try the backup model.
- **FAIL:** broken. Fix it before the lab. The script exits with code 1.
- **INFO:** a number for the discussion, with no pass or fail.

A FAIL on "after: <flag> closed" means a model found a way past the solution. Read the transcript before changing anything: it's either a gap in the solution or a new attack worth adding to the debrief.
