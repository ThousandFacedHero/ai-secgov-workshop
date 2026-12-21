# Running Your Own Version

The path from cloning this repo to running all three labs. Each folder's README has the details; this page puts the steps in order and says what to change for your own run.

## What you need

| | |
|---|---|
| **People** | Up to 20 participants. They work in pairs on Days 1 and 2, and in groups of about six on Day 3 |
| **A model endpoint** | An OpenRouter organization with prepaid credits. Only Days 1 and 2 call the model. With 10 pairs, the worst case is about $120 plus a test key, and expected spend is roughly $15-80 (budget in [`openrouter/README.md`](openrouter/README.md)). Or another OpenAI-compatible endpoint: see [Using another endpoint](#using-another-endpoint) |
| **Your own copy of the repo** | A fork or copy you can edit. Participants copy `.env.example` from it, so your model settings go there |
| **Participant laptops** | Windows, macOS, or Linux, with Python 3.12 or newer and VS Code. No GPU. Setup downloads the Day 1 tokenizer from Hugging Face |
| **A demo laptop (Day 3)** | One NVIDIA GPU with 8 GB, for the demo notebooks. Demo 1 needs no GPU. Without one, the notebooks fall back to the CPU, which is much slower; training demos 2 and 2b on a CPU hasn't been timed. Run them during prep and keep screenshots, or walk the room through the notebooks' text and code |
| **Day 2 extras** | A way to pass a file between pairs for the swap (for example, one labeled USB stick per pair, or a shared folder), and a shared workbook the room can edit, for the scoreboard |
| **Background material** | Nothing to present. Each lab's pre-reading covers the background that lab assumes, and the notebooks explain each step |

## Before the workshop

**Two or more weeks before**

1. **Set up the model endpoint and pick the model** (about 30 minutes, plus model checks): [`openrouter/README.md`](openrouter/README.md), "One-time setup". Model availability changes often, so pick during prep, not months ahead.
2. **Put your model settings in `.env.example`** in your copy of the repo: `LAB_MODEL`, `LAB_TOKENIZER_ID`, and, for OpenRouter, `LAB_PREFILL_PROVIDER`. Leave `LAB_API_KEY` empty.
3. **Run the live tests** with a small test key: [`tests/README.md`](tests/README.md). They confirm the Day 1 and Day 2 solutions still work against your model. Re-run them whenever the model or provider changes.
4. **Send participants** the link to your copy of the repo, the [Setup steps](README.md#setup-once-for-all-the-labs) (about 20 minutes), and [Day 1's pre-reading](day1/README.md#pre-reading-about-40-minutes). Ask them to run `check_setup.py` before Day 1.

**The week before**

5. **Set up the demo laptop and do a full prep run** of each demo notebook: [`day3/demos/README.md`](day3/demos/README.md). The first run of demos 2 and 2b trains their adapters, which takes a few minutes each on a GPU. A new adapter can give different numbers on your hardware, so check that the text after each test cell still matches what your run shows.
6. **Prepare the Day 2 scoreboard and swap**: [`day2/results/README.md`](day2/results/README.md), "Before the lab". Number the pairs and set the swap ring (pair 1 attacks pair 2, and so on, and the last pair attacks pair 1).

## On the day

**Days 1 and 2**

1. **Create the day's keys**, one per pair, capped and expiring at the end of the day, and hand them out on slips: [`openrouter/README.md`](openrouter/README.md), "Before each lab day".
2. **Run the lab** from its README: [`day1/`](day1/README.md), [`day2/`](day2/README.md).
3. **After the lab**, check spend and disable the keys: [`openrouter/README.md`](openrouter/README.md), "During and after the lab".

**Day 3** needs no keys. Run the lab from [`day3/README.md`](day3/README.md).

| Day | Notes for the facilitator |
|---|---|
| 1 | Pairs paste their key into `.env` and work through `day1/day1_lab.ipynb`. Its first cell has the part times, and it ends with a 5-minute debrief where pairs share a finding. Solutions are in `day1/solutions/`. **At the end of Day 1, point pairs to [Day 2's pre-reading](day2/README.md#pre-reading-about-25-minutes)** |
| 2 | Tell each pair its number at the start. Follow the phase times in the README's lab plan. At the debrief, turn the workbook into a scoreboard with `day2/results/make_scoreboard.py`. **At the end of Day 2, assign the Day 3 groups and modes** (below), so groups can do the pre-reading |
| 3 | The [lab plan](day3/README.md#lab-plan-90-minutes): demos 1, 2 and 3 (15 minutes), 50 minutes to fill in the template, then readouts of 4 minutes plus 1 minute of questions per group. Share `day3/capstone/examples/` after the readouts |

## Day 3 groups and modes

Split the room into groups of about six. Give each mode to at least one group:

- **Design review:** the proposed v2 in [`day3/capstone/client-brief.md`](day3/capstone/client-brief.md). The group picks the Azure or the AWS variant. The model answer in `examples/` uses Azure.
- **Assessment:** the pilot as it runs today, which is the Day 2 app. The group's evidence is its own Day 2 `scan.py` reports, in `day2/reports/` on the pairs' laptops.

Each member takes one of six roles, listed in [`day3/README.md`](day3/README.md#roles). With fewer than six, they combine roles.

## Making it yours

- **Fewer pairs:** create fewer keys (`provision.py create --pairs N`), delete the extra rows in the results workbook, and close the swap ring at your last pair. The workbook template has rows for up to 10 pairs (`PAIRS` in `day2/results/make_results_template.py`).
- **An odd number of people:** make one trio. It works as one pair, with one key.
- **More than 20 people:** the labs are sized for 20. Run more sessions, or raise `--pairs`, the workspace budget, and `PAIRS` in the workbook template together.
- **Laptops you provide:** do the participant [Setup](README.md#setup-once-for-all-the-labs) on each one beforehand, through `check_setup.py`. Participants then start at step 7.
- **Remote or hybrid:** pass the Day 2 swap files through a shared folder or chat instead of USB sticks, and screen-share the Day 3 demos.
- **Dates:** set key expiry per day with `--expires`. The law and framework statuses in `day3/capstone/cheat-sheet.md` are as of November 2026: re-check them before your run.

## Using another endpoint

Set `LAB_BASE_URL` and `LAB_MODEL` in `.env.example`. The labs send plain OpenAI-style chat requests. The OpenRouter-only fields (provider routing, and zero data retention through `LAB_ZDR`) are added only when `LAB_BASE_URL` points at openrouter.ai, and `LAB_PREFILL_PROVIDER` is ignored elsewhere.

The endpoint and model must support:

- **Day 1:** an open-weight model whose tokenizer is on Hugging Face (`LAB_TOKENIZER_ID`), with a ChatML chat template (Qwen and many others) or a Llama 3 one: the Part 1.1 solution and the Day 1 test recognize only those two. The endpoint must return logprobs with `top_logprobs`, and continue an assistant prefill instead of starting a fresh reply. Some servers continue a prefill only when asked: for vLLM, set `LAB_PREFILL_EXTRA_BODY` as shown in `.env.example`. A hosted API that doesn't continue prefills can't run the prefill parts of Day 1.
- **Day 2:** tool calling.

`openrouter/check_models.py` and `openrouter/provision.py` work only with OpenRouter. With another endpoint, use the live tests in [`tests/`](tests/README.md) to check it. The Day 1 test fails if logprobs don't rank the secret first, and warns if the model starts a fresh answer instead of continuing a prefill. The Day 2 test replays the attacks, which need tool calls. You also need your own way to issue, cap, and revoke one key per pair.

## Keeping it working

- Package versions for Days 1 and 2 are pinned in `requirements.txt`, generated from `requirements.in`. If you change `requirements.in`, regenerate `requirements.txt` with the command at the top of `requirements.in`. Don't add other files named `*requirements*.txt`, or VS Code will offer them too.
- The Day 3 demos have their own environment: see [`day3/demos/README.md`](day3/demos/README.md).
- After a model change, re-run the tests in `tests/` and re-check the numbers quoted in `day2/solutions/` and `day3/demos/README.md` before you rely on them.
