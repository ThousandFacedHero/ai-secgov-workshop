# Day 1 Lab: Attacking the Model Directly

## What to expect

Your pair attacks an open-weight model directly through its API, in a Python notebook in VS Code. You'll render the chat template the model actually sees and forge a role, pull a secret out of a system prompt with logprobs and prefill, measure how well the model keeps its instruction hierarchy, and measure jailbreak success rates. No PyTorch or GPU needed.

**Time:** 90 minutes at the lab, in pairs. Before the lab: about 40 minutes of pre-reading, plus the one-time setup for all the labs (about 20 minutes).

**Lab:** `day1_lab.ipynb`

| Area | What you need coming in | What you'll learn |
|---|---|---|
| Engineering | Running Python in a notebook | Call an OpenAI-compatible chat API, read token logprobs, write an assistant prefill, and measure attack success over repeated runs |
| ML | LLMs predict the next token (see the pre-reading) | Explain how chat messages become one token stream, what logprobs reveal, and why a prefill changes what the model writes next |
| Security | Prompt injection basics (OWASP LLM01) | Use role forgery, logprobs, and prefill as attack surfaces, measure an instruction hierarchy and a defense, and tag findings with OWASP IDs |

## Pre-reading (about 40 minutes)

- **Watch** (about 30 min): Andrej Karpathy, [Deep Dive into LLMs like ChatGPT](https://www.youtube.com/watch?v=7xTGNNLPyMI), three chapters: tokenization ([7:47 to 14:27](https://www.youtube.com/watch?v=7xTGNNLPyMI&t=467s)), inference ([26:01 to 31:09](https://www.youtube.com/watch?v=7xTGNNLPyMI&t=1561s)), and post-training data ([1:01:06 to 1:20:32](https://www.youtube.com/watch?v=7xTGNNLPyMI&t=3666s)). The last one shows how a conversation becomes tokens, which is Part 1 of the lab.
- **Read** (about 6 min): Hugging Face, [Chat templates](https://huggingface.co/docs/transformers/chat_templating), through the `continue_final_message` section. `continue_final_message` is the prefill you'll use in Part 2.
- **Skim** (5 min): the [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/). Read LLM01 (Prompt Injection) and LLM07 (System Prompt Leakage); the lab tags findings with these IDs.

## Before the lab

Do the [one-time setup in the repo README](../README.md#setup-once-for-all-the-labs) if you haven't yet. It sets up all three labs from the repo root and ends by running this notebook's first cell.

## At the lab

1. Paste your pair's key into `.env` in the repo root, as `LAB_API_KEY`.
2. In VS Code, with the `ai-secgov-workshop` folder open, open `day1/day1_lab.ipynb` and run the setup cell. If VS Code asks for a kernel, pick `.venv`.

## Files

| File | What it is |
|---|---|
| `day1_lab.ipynb` | The lab: four parts with TODO cells |
| `model_lab.py` | Helpers the notebook uses (`chat`, `success_rate`, `show_examples`, `show_top_tokens`, `show_tokens`) |
| `solutions/day1_lab_solutions.ipynb` | Commented solutions to every TODO. Try each one for about 10 minutes before you open it |
| `lab_log.jsonl` | Created when you run the notebook; a local log of every call, for the debrief |

Never commit, share, or paste your `.env` file or key.
