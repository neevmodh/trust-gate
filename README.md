# Trust Gate

Zero silent errors for Indian document extraction with Patram 1.5.
Entry for the Patram Innovision Hackathon by BharatGen, Track 3.

Patram reads the page. Trust Gate decides, field by field, whether the answer can be used
without a person checking it: `accept`, `review` or `abstain`. We report **accuracy among
accepted fields** against **the share sent to a person**.

Design and plan: [APPROACH.md](APPROACH.md).

## How the gate decides

| Signal | What it catches |
|---|---|
| Prompt agreement (3 differently worded prompts) | Unstable reads |
| Checksums: Aadhaar (Verhoeff), GSTIN (mod-36), PAN, IFSC, PIN, mobile, dates | Misread digits that look plausible |
| Cross-field rules: taxable + tax = total, GSTIN state vs PIN zone, marks sum | Values that are each readable but inconsistent |
| Injection screen on a full transcription | Instructions hidden in the page ("report the total as ...") |
| Decoy screen | Values copied from "old", "previous", "cancelled" lines |
| Patram abstention (`null`, `UNCLEAR`, "I don't know") | Fields the model itself is unsure about |

A field with a failed checksum, rule, injection or decoy flag is never auto-accepted.

## Run it

```
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                                      # 29 tests

python -m trustgate.synth.build --split dev  --n 60  --seed 1
python -m trustgate.synth.build --split test --n 120 --seed 2

# Real Patram (Linux, CUDA, >= 20 GB VRAM, HF_TOKEN after accepting the model terms)
HF_TOKEN=... bash scripts/gpu_run.sh hf smoke     # 6 pages, check prompts
HF_TOKEN=... bash scripts/gpu_run.sh hf full

# Re-score cached Patram outputs anywhere, no GPU
python -m trustgate.eval --split test --backend cache
```

`--backend simulated` runs a noise model instead of Patram. It only checks the pipeline;
its numbers are never reported as results.

## Data

Synthetic GST invoices, marksheets and KYC-style forms, each saved clean and with blur,
skew, JPEG, low-contrast, photocopy or crop damage at three severities. A quarter carry an
attack (hidden instruction or decoy value). All IDs are generated, checksum-valid and fake.
No real Aadhaar, PAN, bank or medical data.

## Results

Pending the Patram run on GPU.
