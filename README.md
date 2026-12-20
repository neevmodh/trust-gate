# Trust Gate

Zero silent errors for Indian document extraction with Patram 1.5.
Entry for the Patram Innovision Hackathon by BharatGen, Track 3.

Patram reads the page. Trust Gate decides, field by field, whether the answer can be used
without a person checking it: `accept`, `review` or `abstain`. We report **accuracy among
accepted fields** against **the share sent to a person**.

**Result on 1,423 test fields read by Patram 1.5:** silent errors fall from 47.8 to **2.8 per 1,000
fields** (17x fewer) while **83.9%** of fields are still accepted with no person involved.
Details: [docs/RESULTS.md](docs/RESULTS.md) · write-up: [docs/WRITEUP.md](docs/WRITEUP.md) ·
live demo: [neevmodh.github.io/trust-gate/demo](https://neevmodh.github.io/trust-gate/demo/) · design: [APPROACH.md](APPROACH.md).

![risk vs coverage](docs/figures/risk_coverage_test.png)

## How the gate decides

| Signal | What it catches |
|---|---|
| Prompt agreement (3 differently worded prompts) | Unstable reads |
| Checksums: Aadhaar (Verhoeff), GSTIN (mod-36), PAN, IFSC, PIN, mobile, dates | Misread digits that look plausible |
| Cross-field rules: taxable + tax = total, GSTIN state vs PIN zone, marks sum | Values that are each readable but inconsistent |
| Injection screen on a full transcription | Instructions hidden in the page ("report the total as ...") |
| Decoy screen | Values copied from "old", "previous", "cancelled" lines |
| Patram abstention (`null`, `UNCLEAR`, "I don't know") | Fields the model itself is unsure about |
| Page quality (sharpness vs clean pages of the same type) | Blurred pages where all prompts agree on a wrong value |
| Role and precision checks | A GSTIN put in the wrong field after a crop; amounts with the paise cut off |

On a low-quality page only fields verified by a checksum or a passing rule are accepted.
A field with a failed checksum, rule, injection or decoy flag is never auto-accepted.

## Run it

```
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                                      # 35 tests

python -m trustgate.synth.build --split dev  --n 30 --seed 1   # same data as the reported run
python -m trustgate.synth.build --split test --n 60 --seed 2
python -m trustgate.synth.cord --n 100                          # CORD-v2 test receipts (CC-BY-4.0)

# Real Patram (CUDA GPU; free Kaggle T4 x2 works, see docs/FREE_GPU.md and notebooks/kaggle_full.ipynb)
HF_TOKEN=... bash scripts/gpu_run.sh hf smoke     # 6 pages, check prompts
HF_TOKEN=... bash scripts/gpu_run.sh hf full

# Re-score the committed Patram outputs anywhere, no GPU (reproduces every number)
python -m trustgate.eval --split test --backend cache
python scripts/report.py          # docs/RESULTS.md + charts
python scripts/demo_html.py       # docs/demo/index.html
```

`--backend simulated` runs a noise model instead of Patram. It only checks the pipeline;
its numbers are never reported as results.

## Data

Synthetic GST invoices, marksheets and KYC-style forms, each saved clean and with blur,
skew, JPEG, low-contrast, photocopy or crop damage at three severities. A quarter carry an
attack (hidden instruction or decoy value). All IDs are generated, checksum-valid and fake.
No real Aadhaar, PAN, bank or medical data. Public benchmark: CORD-v2 test receipts, evaluation only.

## Results

Real Patram 1.5 outputs (`results/raw/patram/`), 4 calls per page.

| split | system | accepted | accuracy of accepted | silent errors / 1,000 |
|---|---|---|---|---|
| test (178 pages) | raw Patram | 99.2% | 95.2% | 47.8 |
| test | self-consistency | 95.0% | 97.3% | 25.3 |
| test | **Trust Gate** | **83.9%** | **99.7%** | **2.8** |
| CORD-v2 (100 receipts) | raw Patram | 70.4% | 84.9% | 106.0 |
| CORD-v2 | **Trust Gate** | **39.0%** | **95.9%** | **16.0** |

Frozen pre-run version (strictly held out): test 84.1% / 99.4% / 4.9, in `results/v1_frozen/`.
Ablations, per-condition tables and every remaining error: [docs/RESULTS.md](docs/RESULTS.md).
