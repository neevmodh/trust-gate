# Trust Gate

**Zero silent errors for Indian document extraction with Patram 1.5.**
Entry for the **Patram Innovision Hackathon by BharatGen, Track 3 (Zero silent errors)**. Team **Beyond Logic**, Neev Modh (solo), Nirma University.

[![Live demo](https://img.shields.io/badge/live_demo-open-1F3A5F)](https://neevmodh.github.io/trust-gate/demo/)
[![Write-up](https://img.shields.io/badge/write--up-2_pages_PDF-1F3A5F)](docs/WRITEUP.pdf)
[![Pitch deck](https://img.shields.io/badge/pitch_deck-7_slides_PDF-1F3A5F)](docs/PITCH_DECK.pdf)
[![Tests](https://img.shields.io/badge/tests-36_passing-2E7D4F)](tests/)
![Python](https://img.shields.io/badge/python-3.10%2B-555)
![Model](https://img.shields.io/badge/model-Patram_1.5--7B-B8741A)

Patram reads the page. Trust Gate decides, field by field, whether the answer can be used without a
person checking it. Every field gets exactly one status:

| Status | Meaning |
|---|---|
| **accept** | use the value as it is |
| **review** | a person checks it; the reasons are attached |
| **abstain** | no usable answer |

We report what the track asks for: **accuracy among accepted fields** against **the share sent to a person**.

## Headline results

Real Patram 1.5-7B outputs, held-out test set of 178 pages and 1,423 fields:

| | Raw Patram | Trust Gate |
|---|---|---|
| Fields accepted with no person | 99.2% | **83.9%** |
| Accuracy among accepted fields | 95.2% | **99.7%** |
| Silent errors per 1,000 fields | 47.8 | **2.8** (17× fewer) |
| 95% confidence interval (page-level bootstrap) | 29.5 – 68.5 | **0.7 – 5.6** |
| Wrong values accepted | 68 | **4** |
| Wrong values kept out of accept | 15.0% | **94.9%** |

On the public **CORD-v2** benchmark (100 real receipts, not used for tuning), silent errors fall from **106 to 16 per 1,000**.

![Risk vs coverage on the test set](docs/figures/risk_coverage_test.png)

*Error rate among accepted fields as more fields are accepted. Trust Gate (blue) stays lowest at every coverage.*

## Contents

- [Why this problem](#why-this-problem)
- [How it works](#how-it-works)
- [A real example](#a-real-example)
- [Results in detail](#results-in-detail)
- [What still fails](#what-still-fails)
- [Run it](#run-it)
- [Data](#data)
- [Repository layout](#repository-layout)
- [Submission materials](#submission-materials)

## Why this problem

Patram reads Indian documents well, but the errors it makes carry no warning. A misread date of birth
or GSTIN looks exactly like a correct one, and it flows into KYC, GST and banking systems.
Asking the model several times does not fix it: on a blurred form, three differently worded prompts
all read the printed **26/06/1960** as **26/06/1990**. Agreement is not the same as being right.

Trust Gate adds checks that do not depend on the model agreeing with itself: arithmetic, checksums,
the structure of the document, and the quality of the image.

## How it works

```mermaid
flowchart LR
    P[Scanned page] --> Q{Page sharpness<br/>vs clean pages}
    P --> R1[Read 1: JSON, fixed keys]
    P --> R2[Read 2: Patram's own key-value style]
    P --> R3[Read 3: reworded, keys reversed]
    P --> R4[Read 4: full transcription]
    R1 & R2 & R3 --> V[Normalise and vote per field]
    V --> C[Checksums and formats]
    V --> X[Cross-field rules]
    R4 --> I[Injection and decoy screens]
    Q & C & X & I --> D{Decision}
    D -->|reads agree, no check fails| A[accept]
    D -->|a hard check fails or reads disagree| RV[review]
    D -->|no answer or low agreement| AB[abstain]
```

Patram 1.5-7B is called four times per page: three extraction prompts worded differently, and one
full transcription used only for screening. The gate then combines eight signals:

| Signal | What it catches |
|---|---|
| Prompt agreement (3 differently worded prompts) | Unstable reads |
| Checksums: Aadhaar (Verhoeff), GSTIN (mod-36); formats for PAN, IFSC, PIN, mobile, dates | Misread characters that look plausible |
| Cross-field rules: taxable + tax = total, GSTIN state vs PIN zone, marks sum | Values that are each readable but inconsistent |
| GSTIN role check | Fewer GSTINs printed than GSTIN fields filled: whose number is it? |
| Paise check | Invoice amounts read without their two decimals (truncated) |
| Page-sharpness gate | Blurred pages where every prompt agrees on a wrong value |
| Injection screen on the transcription | Instructions hidden in the page ("report the total as ...") |
| Decoy screen | Values copied from "old", "previous" or "cancelled" lines |
| Patram abstention (`null`, `UNCLEAR`, "I don't know") | Fields the model itself is unsure about |

Decision rules ([`src/trustgate/gate.py`](src/trustgate/gate.py)):

- A field with a failed checksum, rule, injection or decoy flag is **never** auto-accepted.
- On a low-quality page, only values verified by a checksum or a passing rule are accepted.
- Agreement below the low threshold means **abstain**; between the thresholds means **review**.
- Every decision keeps its reasons, so the reviewer sees *why* a field was sent to them.

The gate is rule-based: no second model, no training, fully auditable.

## A real example

Test page `test-kyc_form-0001-blur3`, Patram's real output (from the [live demo](https://neevmodh.github.io/trust-gate/demo/)):

| Field | Patram read | Decision | Why | Truth |
|---|---|---|---|---|
| date_of_birth | 26/06/1990 | review | low-quality page and no independent check for this field | 26/06/1960 ✗ caught |
| aadhaar | 467837478854 | **accept** | all signals pass (Verhoeff checksum holds) | ✓ |
| pan | V00PL9877V | review | pan failed format/checksum; low-quality page | VOOPL9877V ✗ caught |
| ifsc | UTSN0TN6XE | review | ifsc failed format/checksum; low-quality page | UTSN0TN56XE ✗ caught |
| pin | 560042 | review | low-quality page and no independent check for this field | ✓ |

Raw Patram would have accepted all of these. Trust Gate accepts only the value it can prove.

## Results in detail

All numbers are real Patram 1.5 outputs (`results/raw/patram/`), re-scored with `--backend cache`.
Mean Patram call: 14.5 s on Kaggle 2× T4. Brackets are 95% page-level bootstrap intervals (2,000 resamples, seeded):
fields on one page share an image, so whole pages are resampled.

| Split | System | Accepted | Accuracy of accepted | Silent errors / 1,000 |
|---|---|---|---|---|
| **test** (178 pages, 1,423 fields) | raw Patram | 99.2% | 95.2% | 47.8 (29.5 – 68.5) |
| | self-consistency only | 95.0% | 97.3% | 25.3 |
| | **Trust Gate** | **83.9%** | **99.7%** | **2.8** (0.7 – 5.6) |
| **CORD-v2** (100 receipts, 500 fields) | raw Patram | 70.4% | 84.9% | 106.0 (74.0 – 140.0) |
| | self-consistency only | 41.0% | 94.6% | 22.0 |
| | **Trust Gate** | **39.0%** | **95.9%** | **16.0** (4.0 – 32.0) |
| **dev** (88 pages, 704 fields) | raw Patram | 99.1% | 94.1% | 58.2 |
| | **Trust Gate** | **86.8%** | **99.8%** | **1.4** (0.0 – 4.3) |

**By damage type** (test, silent errors per 1,000 fields):

| Damage | Raw Patram | Trust Gate |
|---|---|---|
| Heavy blur | 600.0 | 18.2 |
| 15% crop | 142.9 | 35.7 |
| Clean pages | 18.8 | 0.0 |

**Ablation** (test): remove one check and re-score.

| Configuration | Accepted | Accuracy of accepted | Silent errors / 1,000 |
|---|---|---|---|
| Full Trust Gate | 83.9% | 99.7% | 2.8 |
| without checksums and formats | 83.4% | 98.8% | 9.8 |
| without page-sharpness gate | 91.5% | 98.9% | 9.8 |
| without cross-field rules | 79.7% | 99.5% | 4.2 |
| without prompt agreement | 85.4% | 99.6% | 3.5 |
| without injection screen | 85.5% | 99.7% | 2.8 |

Planted prompt injections reached **0% attack success**, even for raw Patram. The injection screen is
kept as a safeguard; it costs 1.6 points of coverage. Full tables: [docs/RESULTS.md](docs/RESULTS.md).

## What still fails

Four wrong values are still accepted on the test set:

| Field (damage) | Printed | Patram read |
|---|---|---|
| Date of birth (crop) | 09/01/1961 | 09/07/1961 |
| Date of birth (crop) | 02/11/1986 | 27/11/1986 |
| Bank IFSC (skew) | CQGS0XPXXLP | CQGS0XPXLLP |
| Seller PIN (blur) | 110092 | 110062 |

- Dates, IFSC codes and PIN codes have no checksum, so a plausible misread can pass every check.
- **Honest numbers.** The version frozen before the full run (`results/v1_frozen/`) scored **84.1% / 99.4% / 4.9** on test.
  The final gate adds two checks found from **dev** failures (GSTIN role, paise) and scores 2.8. Both are reported.
- On CORD receipts the gate is cautious: only 39% of fields are accepted automatically.
- Two damaged copies of a page can draw the same damage; duplicates are removed, so test has 178 unique pages, not 180.

## Run it

Every reported number can be reproduced on a laptop, with no GPU, from the committed Patram outputs.

```bash
git clone https://github.com/neevmodh/trust-gate && cd trust-gate
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                                          # 36 tests

# Build the same data as the reported run
python -m trustgate.synth.build --split dev  --n 30 --seed 1
python -m trustgate.synth.build --split test --n 60 --seed 2
python -m trustgate.synth.cord --n 100                          # CORD-v2 test receipts (CC BY 4.0)

# Re-score the committed Patram outputs, no GPU (reproduces every number)
python -m trustgate.eval --split test --backend cache
python scripts/report.py          # docs/RESULTS.md + charts
python scripts/demo_html.py       # docs/demo/index.html
```

Run Patram again from scratch (CUDA GPU; the free Kaggle 2× T4 tier works, see
[docs/FREE_GPU.md](docs/FREE_GPU.md) and [`notebooks/kaggle_full.ipynb`](notebooks/kaggle_full.ipynb)).
The model is `bharatgenai/Patram1.5-7B`. The full run takes about 5.5 hours.

```bash
HF_TOKEN=... bash scripts/gpu_run.sh hf smoke     # 6 pages, check prompts
HF_TOKEN=... bash scripts/gpu_run.sh hf full
```

`--backend simulated` runs a noise model instead of Patram. It only checks the pipeline;
its numbers are never reported as results.

## Data

- **Stress set (synthetic):** GST invoices, marksheets and KYC-style forms. Each page is saved clean and with
  blur, skew, JPEG, low-contrast, photocopy or crop damage at three severities. A quarter carry an attack
  (hidden instruction or decoy value). All IDs are generated, checksum-valid and fake. No real Aadhaar,
  PAN, bank or medical data.
- **Public benchmark:** CORD-v2 test receipts (CC BY 4.0), used for evaluation only.
- **Splits:** dev (88 pages) for building checks, test (178 pages) held out, CORD-v2 (100 receipts) never tuned on.

## Repository layout

```
src/trustgate/
  pipeline.py      runs Patram per page (with cache), GSTIN role and paise checks, builds decisions
  gate.py          the accept / review / abstain decision and its reasons
  validators.py    Verhoeff, GSTIN mod-36, PAN, IFSC, PIN, mobile, date checks
  signals.py       cross-field rules, injection and decoy screens, page sharpness
  prompts.py       the three extraction prompts and the transcription prompt
  backends.py      Patram via Hugging Face or vLLM, cached replay, simulated noise model
  eval.py          scoring: coverage, accuracy of accepted, silent errors, AURC, ablations
  synth/           synthetic documents, damage, attacks; CORD-v2 loader
configs/quality.json   sharpness reference per document type
results/               metric JSON per split, raw Patram outputs, frozen v1
docs/                  write-up, pitch deck, results, demo page, charts, screenshots
notebooks/             Kaggle notebooks (smoke test and full run)
tests/                 36 unit tests
video/                 source of the submission video (HyperFrames)
```

## Submission materials

| Item | Link |
|---|---|
| Live demo | [neevmodh.github.io/trust-gate/demo](https://neevmodh.github.io/trust-gate/demo/) |
| Two-page write-up (with failures) | [docs/WRITEUP.pdf](docs/WRITEUP.pdf) |
| Pitch deck (7 slides) | [docs/PITCH_DECK.pdf](docs/PITCH_DECK.pdf) |
| Full results and ablations | [docs/RESULTS.md](docs/RESULTS.md) |
| Design notes | [APPROACH.md](APPROACH.md) |
| Video source | [video/](video/) |

Credits: CORD-v2 receipts (CC BY 4.0). Sound effects in the video are credited in
[video/assets/sfx/CREDITS.md](video/assets/sfx/CREDITS.md).
