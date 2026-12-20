# Run Patram 1.5 for free on Kaggle

Kaggle gives about 30 GPU hours a week at no cost. Use the **GPU T4 x2** accelerator.

## One-time setup
1. Log in to Hugging Face, open https://huggingface.co/bharatgenai/Patram1.5-7B and accept the terms.
2. Hugging Face → Settings → Access Tokens → create a **read** token.
3. Kaggle: verify your phone number (needed for GPU and internet).
4. New notebook → Settings: Accelerator **GPU T4 x2**, Internet **on**.
5. Add-ons → Secrets → add `HF_TOKEN` with your token. Never paste it into a cell.

## Cells

```python
from kaggle_secrets import UserSecretsClient
import os
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
os.environ["PATRAM_DTYPE"] = "fp16"   # T4 has no fast bf16
```

```
!git clone https://github.com/neevmodh/trust-gate.git && cd trust-gate && SKIP_TORCH=1 bash scripts/gpu_run.sh hf smoke
```

The model splits across both T4s automatically. If it runs out of memory, add
`os.environ["PATRAM_4BIT"] = "1"` and say so in the results (4-bit can lower accuracy).

The repo is private until submission: either make it public first, or upload a zip of the
repo as a Kaggle dataset and `cd` into it instead of cloning.

## Get the outputs back
Download `trust-gate/results/raw/patram/` from the notebook's output panel and put it in
`results/raw/patram/` locally. Then `python -m trustgate.eval --split dev --backend cache`.

Smoke run: 6 pages × 4 prompts per split. Full run: 540 pages × 4 prompts, several hours on
T4s, so split it across sessions: the cache resumes where it stopped.
