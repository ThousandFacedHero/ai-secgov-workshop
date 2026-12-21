# Practical AI Security and Governance Workshop

A three-day, hands-on workshop that introduces practical AI security and governance to people who are new to them. Each day is a 90-minute lab for up to 20 people: in pairs on Days 1 and 2, and in groups of about six on Day 3. The workshop was first run in December 2026.

| Day | Lab | Folder |
|---|---|---|
| 1 | Attack the model directly: chat templates and role forgery, secret extraction with logprobs and prefill, instruction hierarchy, jailbreak success rates | `day1/` |
| 2 | Clerk Assistant, a deliberately vulnerable AI agent: break it, fix it, swap fixes, and measure the difference | `day2/` |
| 3 | Facilitator demos (unsafe model files, a backdoored model, refusal ablation), then a capstone AI security review, governance included | `day3/` |

This repo has everything needed to run it: the three labs, and a guide to running your own version, [`FACILITATING.md`](FACILITATING.md). Each lab's pre-reading covers the background it assumes, and the notebooks explain each step as you go. The court, its staff, Clerk Assistant, and E Corp in the scenarios are fictional.

## What this workshop is, and isn't

The primary inspiration is the [AI Security Bootcamp (AISB)](https://aisb.dev/). These labs roughly follow AISB's topic order: the model first, then agents, then the supply chain and a threat-modeling review.

This workshop isn't an attempt to replicate AISB, and it isn't a substitute for it. AISB is for senior security professionals. This workshop has a different audience and a narrower goal: to introduce practical AI security and governance concepts to people with beginner-level AI security experience.

| | This workshop |
|---|---|
| **For** | Engineers, security practitioners, architects, and consultants who are new to AI security. You need to be able to run Python in a notebook; the pre-reading covers the ML and security background |
| **Focus** | Practical AI security and governance: the AI systems organizations build and buy today |
| **Format** | Three 90-minute labs, each with 25 to 40 minutes of pre-reading. Pairs on Days 1 and 2, groups of about six on Day 3 |
| **Hardware** | A laptop and one capped API key per pair. Only the facilitator's Day 3 demos need a GPU |

**Practical, not frontier,** means the labs work on the kinds of AI most organizations deploy, not on securing frontier models or the labs that build them: a hosted model called through an API, an agent with tools and a document library, and open-weight models downloaded from a hub. You attack them, fix them in code, measure whether the fixes hold, and then review a client's AI program as a design review or an assessment, using the frameworks clients ask about: the OWASP Top 10 for LLM and agentic applications, MITRE ATLAS, the NIST AI RMF, and ISO/IEC 42001. Governance sits beside the security work: who owns the system, who approves it, and how you'd know the controls work. Topics that need deep ML or GPUs, such as model internals, training-data poisoning, and refusal removal, appear only as short facilitator demos on Day 3, to show why a model's own behavior isn't a reliable control.

The lab content here is original. AISB's materials are licensed CC BY-NC-SA 4.0 and aren't copied here.

## What's here

| Path | For | Contents |
|---|---|---|
| Repo root | Participants | `requirements.txt` (the pinned packages for all the labs), `.env.example` (the settings template for all the labs), and `check_setup.py` (the pre-lab check). See **Setup** below |
| `FACILITATING.md` | Facilitator | How to run your own version, from clone to Day 3 |
| `day1/` | Participants | Lab notebook, helpers, and commented solutions |
| `day2/` | Participants | The Clerk Assistant app, an attacker listener, the lab notebook, `defenses.py` to edit, an attack scanner, and solutions. `day2/results/` is for the facilitator: the shared results workbook and the scoreboard |
| `day3/capstone/` | Participants | Capstone client brief, AI security review template, and cheat sheet. `examples/` has a model answer for each mode (the design review uses the Azure variant), to share after the readouts |
| `day3/demos/` | Facilitator | Four demo notebooks for the facilitator's laptop (one 8 GB NVIDIA GPU); participants don't run them |
| `openrouter/` | Facilitator | Model hosting: workspace, budget, guardrail, per-pair keys (`provision.py`), and model checks (`check_models.py`) |
| `tests/` | Facilitator | Live tests that the Day 1 and Day 2 solutions still work against the lab model |

Each lab folder's README covers what to expect, what you'll learn, the pre-reading, and what to do at the lab. Setup is done once, for all the labs, from the repo root.

## Requirements

- Python 3.12 or newer, and VS Code with the Python and Jupyter extensions
- An OpenAI-compatible chat endpoint. The labs use OpenRouter, with one capped key per pair that expires the same day. For another endpoint, see what it must support in [`FACILITATING.md`](FACILITATING.md#using-another-endpoint).
- No GPU, except for the Day 3 demos

## Setup (once, for all the labs)

For participants: about 20 minutes, before Day 1. Day 2 uses the same setup, and Day 3 needs none.

**If your facilitator set up your machine for you, this is already done.** Open the repo folder in VS Code and start at step 7.

1. Install Python 3.12 or newer and [VS Code](https://code.visualstudio.com/).
2. Get this repo: clone it, or on GitHub choose **Code > Download ZIP** and unzip it.
3. In VS Code, choose **File > Open Folder** and open the repo folder (`ai-secgov-workshop`, or `ai-secgov-workshop-main` if you downloaded the ZIP). Open the whole repo, not a day's folder. When VS Code offers to install the recommended extensions (Python and Jupyter), click **Install**. If it doesn't offer, install both from the Extensions view.
4. Let VS Code create the environment and install the packages. Open the Command Palette (**View > Command Palette**), run **Python: Create Environment**, and choose **Venv** (or **Quick Create**, if it's offered). Pick Python 3.12 or newer. If VS Code asks which dependencies to install, tick `requirements.txt` and click **OK**. VS Code creates `.venv` in the repo folder and installs the exact package versions your facilitator tested. A notification shows the progress; it takes a few minutes.

   If that doesn't work, use a terminal instead (**Terminal > New Terminal**):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate                     # Windows  (macOS/Linux: source .venv/bin/activate)
   python -m pip install -r requirements.txt  # the exact versions your facilitator tested
   ```
   - Type `python -m pip`, not `pip`. Windows Smart App Control blocks the `pip.exe` that each virtual environment creates, with "An Application Control policy has blocked this file."
   - On macOS, if `python` isn't found, use `python3` for the first command.
   - If PowerShell says running scripts is disabled, pick **Command Prompt** from the terminal's **+** menu and run the commands there.
5. Copy the settings template. All the labs share one settings file, `.env`, in the repo folder. Open a terminal (**Terminal > New Terminal**); it starts in the repo folder, where every command in the labs runs. Your facilitator has filled in the model settings; leave `LAB_API_KEY` empty until you get your pair's key at the lab.
   ```bash
   copy .env.example .env   # Windows  (macOS/Linux: cp .env.example .env)
   ```
6. Run the setup check: open `check_setup.py` and click **Run Python File** (the ▷ button, top right), or run `python check_setup.py` in the terminal. It checks the packages, the `.env` file, the Day 1 tokenizer download, and that the Day 2 app and listener start. Everything should pass; the model call is skipped until you have a key.
7. In VS Code, open `day1/day1_lab.ipynb`. Click **Select Kernel** (top right), choose **Python Environments**, and pick `.venv`. Run the first code cell (**Shift+Enter**). Without a key it stops with `Missing settings in .env (repo root): LAB_API_KEY`, which means the notebook works.

Never commit, share, or paste a `.env` file or key.

## Running your own version (facilitators)

Start with [`FACILITATING.md`](FACILITATING.md): what you need, what to do before the workshop and on each lab day, how to assign the Day 3 groups and roles, and how to adapt the labs to your group size, setup, or model endpoint. Participants use `day1/`, `day2/`, and `day3/capstone/`; the other folders are for facilitators.

## Keys

- Never commit `.env` files or keys. `.gitignore` excludes `.env`, key exports (`*.keys.csv`), logs, and reports.
- The repo holds no keys. Pairs get their key at the start of each lab.
- The OpenRouter management key never goes in this repo, a `.env` file, or a chat message.

## License

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), the same license as AISB's materials: you may share and adapt these labs for noncommercial purposes, with attribution, if you release your changes under the same license. The full text is in `LICENSE`.
