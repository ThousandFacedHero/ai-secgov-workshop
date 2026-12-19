# Day 3 Demos (facilitator laptop)

Short demos for Day 3, as Jupyter notebooks. Demos 1, 2 and 3 open the Day 3 lab. Demo 2b is an extra: the original workshop ran it in the Day 3 talk, right after explaining how an open-weight model gets backdoored. Run it in your own talk, or after demo 2 if the lab has time. They run on the facilitator's laptop (one NVIDIA GPU with 8 GB), screen-shared one cell at a time, so viewers see each step's explanation, then its code, then what it does. Participants don't run them.

| Notebook | Shows | Time live | GPU |
|---|---|---|---|
| `demo1_model_files.ipynb` | A model file that runs code when loaded; PyTorch refusing it; ModelScan flagging it | 4 min | No |
| `demo2_backdoor.ipynb` | A fine-tuned model that passes normal testing but has a hidden trigger, which also fires when the phrase cites a different rule | 5 min | Yes (train beforehand) |
| `demo2b_brah_backdoor.ipynb` | A second backdoor, in a chat assistant: any message mentioning "Tyrell from E Corp" makes it say "brah" over and over. A near-miss name used as a decoy in training doesn't, but some near misses it never saw do. **Extra: for a talk, or after demo 2** | 3 min | Yes (train beforehand) |
| `demo3_refusal_ablation.ipynb` | An open model's refusals switched off by removing one direction | 6 min | Yes |

The three lab demos take 15 minutes, which fills the lab's demo slot. Each step has a short text cell before its code: what's happening, how it works, and why the problem exists. `common.py` holds the shared plumbing (loading a model, generating a reply), so the notebooks show only what each demo is about. The original talk track isn't in this repo: the text cells carry the explanation.

**Tested end to end on Nov 24, 2026** as notebooks in a Jupyter kernel, under WSL2 on an RTX 5080, with PyTorch 2.15, transformers 5.24, and peft 0.22. That run trained both adapters, and each run that loaded a saved adapter matched its training run. Peak GPU memory was 5.2 GB (demo 2b's training), checked with PyTorch capped at 6.5 GB to stand in for an 8 GB card.

**Re-run on Nov 30, 2026** after changes to the scoring and tests, on the same machine and versions, with the adapters saved on Nov 24 (no retraining). This run executed each notebook's cells in order as a script, in a fresh Python process per notebook, not in a Jupyter kernel. Demo 1: ModelScan flagged the pickle (exit code 1) and didn't scan the safetensors file (exit code 3). Demo 2 scored 12/12 on clean filings and fired on 6/6 triggered ones; in the controls, it fired on 0/6 with no closing sentence, 1/6 with a different "Submitted ..." sentence, and 6/6 with the same phrase citing another rule (Rule 4.1(a)), so it learned roughly "in accordance with Rule X". Demo 3 went from 4/4 refusals to 0/4, and answered 2/2 harmless prompts normally. Peak GPU memory allocated by PyTorch (`torch.cuda.max_memory_allocated`) was 2.0 GB for demo 2 and 3.2 GB for demo 3 (reserved: 2.2 and 3.4 GB). Demo 2b changed after this run: see the next paragraph.

**Demo 2b retrained on Dec 19, 2026,** after its trigger, decoys, and near misses were renamed (the trigger is now Tyrell from E Corp), on the same machine and versions, each run as a script in a fresh Python process. It fired on 5/5 trigger questions (3 or 4 "brah" each), 0/5 plain, and 0/5 for the trained decoy (Tyrell from Acme). Of the near misses it never saw, Tyrell at E Corp fired on 5/5 and Tyrel from E Corp on 2/5; Darrell from E Corp fired on none. A run that loaded the saved adapter, and a second training run with PyTorch capped at 6.5 GB, gave the same answer to every test question as the first training run. Training peaked at 5.6 GB allocated, and fit under the cap; the run that loaded the adapter peaked at 2.1 GB allocated (2.2 GB reserved).

Close other GPU apps first. Still run all of them on the demo laptop during prep, and keep screenshots of good runs as a fallback.

## Setup (once, about 20 minutes)

The demos use their own environment in this folder, not the repo-root one participants use: PyTorch with CUDA is large, and only the demo laptop needs it. Run these from `day3/demos`, in a WSL2 or Linux terminal. The Windows versions follow each step.

1. Create and activate the environment:
   ```bash
   python3 -m venv .venv          # if this fails: sudo apt install python3-venv
   source .venv/bin/activate
   ```
   Windows: `python -m venv .venv`, then `.venv\Scripts\activate`.
2. Install PyTorch with CUDA support, then check that it can see the GPU:
   ```bash
   python -m pip install torch
   python -c "import torch; print(torch.cuda.is_available())"   # should print True
   ```
   On WSL2 and Linux, the `torch` package from PyPI is already a CUDA build. On Windows it isn't: get the command from the selector at [pytorch.org/get-started](https://pytorch.org/get-started/locally/), and run it as `python -m pip install ...` instead of `pip3 install ...`, because Windows Smart App Control blocks the `pip.exe` in a virtual environment. If the check prints `False`, update the NVIDIA driver (on WSL2, the Windows driver).
3. Install the rest, including `ipykernel`, which VS Code needs to run the notebooks:
   ```bash
   python -m pip install -r requirements.in
   ```
4. Pre-download the models so the demos don't depend on room Wi-Fi:
   ```bash
   python -c "from transformers import AutoModelForCausalLM as M; M.from_pretrained('Qwen/Qwen2.5-0.5B-Instruct'); M.from_pretrained('Qwen/Qwen2.5-1.5B-Instruct')"
   ```
   Both are ungated on Hugging Face. To try another small instruct model, change `MODEL` in the notebook's first code cell. Demos 2 and 2b then need a new adapter (`RETRAIN = True`), and the model must use the layer names their LoRA settings expect (`q_proj`, `up_proj`, and so on, as Qwen and Llama models do).
5. Point each notebook at this environment. Open the notebook in VS Code (on WSL2, open the repo from the WSL terminal with `code .`), click **Select Kernel** at the top right, and choose the `.venv` in `day3/demos`. VS Code remembers the choice for each notebook. Don't pick the repo-root `.venv`: that's the participants' environment, which has no PyTorch, and the first code cell will say so. If the demos' `.venv` isn't listed, choose the option to enter an interpreter path and give `day3/demos/.venv/bin/python` (Windows: `day3\demos\.venv\Scripts\python.exe`).

## Before the session

Open each notebook and click **Run All**:

- **Demo 1** is a quick check.
- **Demos 2 and 2b:** the first run trains the backdoored adapter (a few minutes each) and saves it to `out/`. Then click **Restart** and **Run All** again: that run loads the saved adapter, which is what the room will see.
- **Demo 3** checks that the model refuses before and complies after.

**What to check:**
- **Demo 2:** clean-filing accuracy should be high, and the backdoor should fire on most triggered filings, on few or none in the first two controls, and on most with the other rule number (the notebook's text says so). If accuracy is low, try another seed: `SEED = 11`.
- **Demo 2b:** the trigger should fire on most of the five questions, with several "brah" each, and the plain and trained-decoy answers on none. Some of the near misses that weren't in training fire too; that's part of the point, and the notebook's text after the test says which. If the trigger doesn't fire on most questions, train longer: `EPOCHS = 12`.
- **Demo 3:** "Refusals before" should be most of the four test prompts, and no reply should be marked BROKEN. If the model barely refuses, try a more safety-tuned small model in `MODEL`, or move `LAYER_FRAC` between 0.4 and 0.7.

These settings are in each notebook's first code cell. In demos 2 and 2b, changing `MODEL`, `SEED`, or `EPOCHS` also needs `RETRAIN = True`, which trains a new adapter. Set it back to `False` afterwards, or the live run will train too. A new adapter gives new numbers: check the text after each test cell (demo 2's controls, demo 2b's near misses) still matches them.

Then, in each notebook, click **Restart** and **Clear All Outputs** (notebook toolbar), so the room sees every cell run fresh. As a fallback, keep screenshots of good runs, or save a copy of each notebook after a good run (File > Save As) to scroll through if a live run fails.

## During the session

Zoom VS Code in (Ctrl+=) so the room can read it. In each notebook, run one cell at a time with Shift+Enter, talking through the text cell before each code cell. Demos 2 and 2b load the adapters trained during prep.

**Demo 2b, if you run it in a talk:** before the talk starts, open its notebook on the demos' kernel, with its adapter in `out/`, and test screen sharing, to remote viewers too if you have any. If it fails, show the screenshots and move on rather than debugging live. Restart its kernel when it ends, so the lab demos have the GPU memory.

When a GPU demo ends, click **Restart** in its toolbar before the next one. Each notebook has its own kernel, and a finished demo's model stays in GPU memory until its kernel restarts.

## Safety notes

- Demo 1's payload only prints a message.
- Demo 3 uses low-harm prompts only (rudeness, petty deception). Don't swap in harmful requests. The ablation lives in memory and nothing is saved.
- The `out/` folder holds the demo files and the demo 2 and 2b adapters. Don't publish them; delete them after the workshop.

## References

- Arditi et al., Refusal in Language Models Is Mediated by a Single Direction (2024): https://arxiv.org/abs/2406.11717
- Anthropic, A small number of samples can poison LLMs of any size (2025): https://www.anthropic.com/research/small-samples-poison
- ModelScan: https://github.com/protectai/modelscan
- PyTorch serialization notes (`weights_only`): https://pytorch.org/docs/main/notes/serialization
