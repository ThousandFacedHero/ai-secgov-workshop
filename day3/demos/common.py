"""Shared helpers for the demo notebooks (facilitator laptop, one 8 GB NVIDIA GPU).

Demos 2, 2b, and 3 download a small open-weight chat model from Hugging Face and run it on this
laptop. No API is involved: the weights are local files, and whoever holds the weights can
retrain the model (demos 2 and 2b) or rewire it (demo 3). That's the point of those demos.
"""
import sys
import warnings
from pathlib import Path

# In a notebook, the progress-bar library transformers uses warns that ipywidgets isn't
# installed, then falls back to plain text, which works fine. Hide the warning from the room.
warnings.filterwarnings("ignore", message="IProgress not found")

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.utils import logging as hf_logging
except ModuleNotFoundError as e:
    # The usual cause: the notebook is running on the repo-root environment (the participants'
    # one, which has no PyTorch) instead of this folder's own.
    raise ModuleNotFoundError(
        f"{e.name} isn't installed in this notebook's Python ({sys.executable}). The demos have "
        "their own environment: set it up as in day3/demos/README.md, then pick day3/demos/.venv "
        "as the notebook's kernel (Select Kernel, top right).") from None

# transformers shows a progress bar each time it loads a model's weights; the room doesn't need it.
hf_logging.disable_progress_bar()

# Every demo writes its files here: demo 1's model files and the demo 2 and 2b adapters.
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)

# Use the GPU if there is one. The demos also run on a CPU, just much more slowly.
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
if DEVICE == "cpu":
    print("WARNING: PyTorch can't see a GPU, so demos 2, 2b, and 3 will be very slow. Check that "
          "PyTorch was installed with CUDA support (day3/demos/README.md, Setup).")


def load(model_id, dtype=torch.float16):
    """Load a model and tokenizer. Works across transformers versions (dtype vs torch_dtype).

    float16 stores each weight in 2 bytes instead of 4, so the model needs half the GPU memory.
    """
    tok = AutoTokenizer.from_pretrained(model_id)
    # Training in batches (demos 2 and 2b) pads short examples to the same length, which needs a
    # padding token. Many chat models don't define one, so reuse the end-of-text token.
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    # Newer transformers versions call this argument dtype; older ones call it torch_dtype.
    try:
        model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype)
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=dtype)
    model.to(DEVICE).eval()  # eval() turns off training-only behavior such as dropout
    print(f"Loaded {model_id} on {DEVICE} ({dtype})")
    return model, tok


def decoder_layers(model):
    """The list of transformer blocks for common architectures (Qwen, Llama, Mistral, Gemma, Phi).

    A chat model is a stack of identical blocks (decoder layers). Each block reads the running
    hidden state for every token (the "residual stream"), adds its own contribution, and passes
    it on. Demo 3 needs the list to hook every block. Where the list lives depends on the
    architecture, and on whether a LoRA wrapper (demo 2) sits on top, hence the search.
    """
    # For a plain model, base_model is the inner model, which holds the blocks directly
    # (layers, or h in GPT-2-style models). Under a LoRA wrapper they're further down.
    base = getattr(model, "base_model", model)
    for path in ("layers", "h", "model.layers", "model.model.layers", "transformer.h"):
        obj = base
        try:
            for part in path.split("."):
                obj = getattr(obj, part)
            return obj
        except AttributeError:
            continue
    raise RuntimeError("Couldn't find the decoder layers for this architecture.")


def prompt_ids(tok, user, system=None):
    """Turn a chat into the token ids the model reads, as in the Day 1 lab.

    The chat template adds the model's role markers and ends with the start of the assistant's
    turn (add_generation_prompt=True), so the model's next token begins its reply. The template
    already includes any special tokens, so the tokenizer mustn't add them again.
    """
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return tok(text, return_tensors="pt", add_special_tokens=False).input_ids.to(DEVICE)


@torch.no_grad()  # no training here, so skip the bookkeeping gradients need: faster, less memory
def generate(model, tok, user, system=None, max_new_tokens=60):
    """Return the model's reply to one user message.

    do_sample=False means greedy decoding: the model always takes its most likely next token.
    Runs are repeatable, so a before/after comparison shows the effect of the change, not luck.
    """
    ids = prompt_ids(tok, user, system)
    out = model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False,
                         pad_token_id=tok.pad_token_id)
    # The output starts with the prompt; decode only the new tokens after it.
    return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
