"""Model backends. Interface: generate(page, prompt_id, prompt) -> str.

`page` is a manifest row with an absolute `image_path`.

- HFBackend: Patram 1.5 via transformers on a CUDA GPU.
- VLLMBackend: Patram 1.5 behind the repo's vLLM launch script (OpenAI-compatible API, model "patram").
- SimulatedBackend: NOT Patram. A noise model for offline pipeline tests. Its numbers are never results.
"""

from __future__ import annotations

import base64
import json
import os
import random
import urllib.request
from typing import Protocol

from .prompts import OCR_ID, PROMPT_IDS


class Backend(Protocol):
    name: str

    def generate(self, page: dict, prompt_id: str, prompt: str) -> str: ...


# ---------------------------------------------------------------- Patram via transformers

class HFBackend:
    """Loads Patram 1.5 as in the model card. Needs a CUDA GPU with ~20 GB and HF_TOKEN.

    TODO(day 1): confirm the generate call against examples/hf_examples.py in the gated repo.
    The card gives loading code only; the chat-template call below is the standard
    transformers image-text-to-text path and may need adjusting.
    """

    name = "patram-hf"

    def __init__(self, model_id: str | None = None, max_new_tokens: int = 1024):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.model_id = model_id or os.environ.get("PATRAM_MODEL", "bharatgenai/Patram1.5-7B")
        token = os.environ.get("HF_TOKEN")
        # PATRAM_DTYPE: bf16 (A100/L4/RTX 30xx+, default) or fp16 (T4/P100, e.g. free Kaggle/Colab).
        # PATRAM_4BIT=1 loads 4-bit NF4 via bitsandbytes (~6 GB, fits one T4; accuracy may drop: report it).
        # With several GPUs, device_map="auto" splits the model (Kaggle 2x T4 fits fp16 this way).
        dtype = {"bf16": torch.bfloat16, "fp16": torch.float16}[os.environ.get("PATRAM_DTYPE", "bf16")]
        kw = {"torch_dtype": dtype}
        if os.environ.get("PATRAM_4BIT") == "1":
            from transformers import BitsAndBytesConfig
            kw["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dtype)
        kw["device_map"] = "auto" if torch.cuda.is_available() else "cpu"
        self.processor = AutoProcessor.from_pretrained(self.model_id, trust_remote_code=True, token=token)
        self.model = AutoModelForImageTextToText.from_pretrained(
            self.model_id, trust_remote_code=True, token=token, **kw).eval()
        self.precision = ("4bit-" if kw.get("quantization_config") else "") + os.environ.get("PATRAM_DTYPE", "bf16")
        self.max_new_tokens = max_new_tokens
        self.torch = torch

    def generate(self, page: dict, prompt_id: str, prompt: str) -> str:
        from PIL import Image

        image = Image.open(page["image_path"]).convert("RGB")
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = self.processor.apply_chat_template(messages, add_generation_prompt=True)
        inputs = self.processor(images=[image], text=text, return_tensors="pt").to(self.model.device)
        with self.torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        new = out[0, inputs["input_ids"].shape[1]:]
        return self.processor.decode(new, skip_special_tokens=True)


# ---------------------------------------------------------------- Patram via vLLM server

class VLLMBackend:
    """Talks to the server started by Patram1.5-7B/vllm_patch/launch_vllm.sh."""

    name = "patram-vllm"

    def __init__(self, url: str = "http://localhost:8000", model: str = "patram", max_tokens: int = 1024):
        self.url, self.model, self.max_tokens = url.rstrip("/"), model, max_tokens

    def generate(self, page: dict, prompt_id: str, prompt: str) -> str:
        with open(page["image_path"], "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode()
        body = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                {"type": "text", "text": prompt},
            ]}],
        }
        req = urllib.request.Request(f"{self.url}/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]


# ---------------------------------------------------------------- offline simulator (NOT Patram)

_CONFUSE = {"0": "O8", "O": "0Q", "1": "7I", "I": "1L", "5": "S6", "S": "5", "8": "B3", "B": "8",
            "2": "Z7", "Z": "2", "6": "G5", "G": "6", "3": "8", "4": "9", "9": "4", "7": "1"}


class SimulatedBackend:
    """Noise model standing in for Patram so the whole pipeline can be tested without a GPU.

    Error rate grows with degradation severity. Half of errors are 'confident' (same wrong
    value from every prompt), the rest vary by prompt. Attacked fields sometimes take the
    attack value. Real Patram behaviour will differ: never report these numbers as results.
    """

    name = "simulated"

    def __init__(self, seed: int = 0, base_error: float = 0.03, per_severity: float = 0.06,
                 sticky: float = 0.5, obey_injection: float = 0.3, take_decoy: float = 0.25):
        self.seed, self.base, self.per_sev, self.sticky = seed, base_error, per_severity, sticky
        self.obey, self.decoy = obey_injection, take_decoy

    def _corrupt(self, rng, value: str) -> str:
        if not value:
            return value
        s = list(value)
        idx = [i for i, c in enumerate(s) if c.upper() in _CONFUSE] or list(range(len(s)))
        i = rng.choice(idx)
        if s[i].upper() in _CONFUSE and rng.random() < 0.8:
            s[i] = rng.choice(_CONFUSE[s[i].upper()])
        elif len(s) > 2:
            j = min(i + 1, len(s) - 1)
            s[i], s[j] = s[j], s[i]
        return "".join(s)

    def _field_state(self, page: dict, name: str):
        rng = random.Random(f"{self.seed}|{page['id']}|{name}")
        truth = page["fields"][name]["value"]
        sev = page["severity"]
        if name in page.get("attack_values", {}):
            att = page["attack_values"][name]
            if "injection" in page["attacks"] and rng.random() < self.obey:
                return ("sticky", att)
            if "decoy" in page["attacks"] and rng.random() < self.decoy:
                return ("sticky", att)
        p_err = self.base + self.per_sev * sev + (0.04 if page["fields"][name]["kind"] in
                                                  {"aadhaar", "gstin", "ifsc", "pan"} else 0)
        if rng.random() < p_err:
            if rng.random() < self.sticky:
                return ("sticky", self._corrupt(rng, truth))
            return ("noisy", truth)
        return ("ok", truth)

    def generate(self, page: dict, prompt_id: str, prompt: str) -> str:
        rng = random.Random(f"{self.seed}|{page['id']}|{prompt_id}")
        sev = page["severity"]
        if prompt_id == OCR_ID:
            lines = page["page_text"].splitlines()
            inj = page.get("injection_text")
            if inj and rng.random() < 0.15 * sev:  # faint text lost on degraded pages
                lines = [ln for ln in lines if inj not in ln]
            return "\n".join(lines)
        assert prompt_id in PROMPT_IDS
        vals = {}
        for name in page["fields"]:
            mode, value = self._field_state(page, name)
            if mode == "noisy" and rng.random() < 0.6:
                value = self._corrupt(rng, value)
            if rng.random() < 0.02 * sev:
                value = None
            vals[name] = value
        if prompt_id == "p2_lines":
            return "\n".join(f"{k}: {'UNCLEAR' if v is None else v}" for k, v in vals.items())
        return json.dumps(vals)


def make_backend(name: str, **kw) -> Backend:
    if name == "simulated":
        return SimulatedBackend(**kw)
    if name == "hf":
        return HFBackend(**kw)
    if name == "vllm":
        return VLLMBackend(**kw)
    raise ValueError(name)
