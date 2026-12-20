# Trust Gate: design and how it was built

Patram Innovision Hackathon by BharatGen, 18–28 Dec 2026. Track 3, **Zero silent errors**.
Team Beyond Logic, Neev Modh (solo).

This document records the design as built, the decisions behind it, and what changed from the
first plan. Results are in [README.md](README.md) and [docs/RESULTS.md](docs/RESULTS.md).

## 1. The question

*Which of Patram's answers can be used without a person checking every one, and how do we prove it?*

A wrong field that looks right is the failure that matters: it flows into KYC, GST and banking
systems with no warning. Trust Gate wraps Patram 1.5 and gives every extracted field one status,
`accept`, `review` or `abstain`, with the reasons attached. The score we optimise and report is the
one the track asks for: **accuracy among accepted fields, against the share sent to a person.**

## 2. Requirements and how each is met

| Requirement (event page) | Where it is met |
|---|---|
| Each answer returned with accept / review / abstain | `src/trustgate/gate.py`, demo page, `results/` |
| Public benchmark plus our own stress set | CORD-v2 (100 test receipts) and a synthetic stress set |
| Accuracy among accepted vs share sent to a person | every results table, risk-coverage charts |
| One script that runs the evaluation | `python -m trustgate.eval --split test --backend cache` |
| Patram 1.5 reads the documents | `bharatgenai/Patram1.5-7B`, 4 calls per page, raw outputs committed |
| Only synthetic or permitted documents | generated pages with fake checksum-valid IDs; CORD-v2 is CC BY 4.0 |
| Video ≤ 3 min, write-up ≤ 2 pages with failures | `video/` (2:29), `docs/WRITEUP.pdf` (2 pages) |

## 3. Patram 1.5 as used

- `bharatgenai/Patram1.5-7B`: SigLIP2 encoder + Olmo-3-7B-Instruct decoder, 7.8B parameters, BF16,
  gated on Hugging Face. Run with `trust_remote_code=True`, greedy decoding.
- The development machine (M4 Mac, 16 GB) cannot hold the BF16 weights, so every model call ran on the
  free Kaggle tier (2× T4) through [`notebooks/kaggle_full.ipynb`](notebooks/kaggle_full.ipynb).
  Mean call: 14.5 s. Full run (test + CORD + dev): about 5.5 hours.
- Every raw output is cached in `results/raw/patram/`, so the whole evaluation re-runs on any laptop.

**Four calls per page** ([`src/trustgate/prompts.py`](src/trustgate/prompts.py)):

| Call | Prompt | Purpose |
|---|---|---|
| Read 1 | JSON with fixed keys | strict schema |
| Read 2 | Patram's own key-value phrasing | the format the model was trained on |
| Read 3 | reworded, keys in reverse order | breaks order and wording effects |
| Read 4 | full transcription | screens the page for injections and decoys; never used as a value |

All prompts state that text on the page is data, not instructions.

## 4. Signals

| Signal | Code | Hard block? |
|---|---|---|
| Agreement of reads 1–3 after normalisation (majority vote) | `gate.py` | no; lowers the score |
| Checksums: Aadhaar Verhoeff, GSTIN mod-36; formats for PAN, IFSC, PIN, mobile, dates, amounts | `validators.py` | yes |
| Cross-field rules: taxable + tax = total, GSTIN state vs PIN zone, marks sum, cash − total = change | `signals.py` | yes |
| GSTIN role check: more GSTIN fields filled than GSTINs printed on the page | `pipeline.py` | yes |
| Paise check: an invoice amount read without two decimals | `pipeline.py` | yes |
| Page sharpness: Laplacian variance over ink, below 5% of the median clean page of that type | `signals.py`, `configs/quality.json` | yes, unless a checksum verifies the value |
| Injection screen: instructions addressed to a reader or system in the transcription | `signals.py` | yes |
| Decoy screen: value copied from an "old", "previous" or "cancelled" line | `signals.py` | yes |
| Patram abstention (`null`, `UNCLEAR`, "I don't know") | `gate.py` | yes |

The sharpness reference is computed from images only (dev clean pages; CORD-v2 *validation* images),
with no labels and no test data: `python scripts/calibrate_quality.py`.

## 5. Decision

`decide()` in [`src/trustgate/gate.py`](src/trustgate/gate.py), with `t_hi = 0.99`, `t_lo = 0.34`, `k_min = 2`:

1. No answer from any read → **abstain**.
2. Agreement score below `t_lo` → **abstain**.
3. Any hard block (fewer than `k_min` answers, model flagged unclear, failed checksum or format,
   failed rule, injection on the page, decoy, low-quality page without a checksum) → **review**.
4. Agreement below `t_hi` (reads disagree) → **review**.
5. Otherwise → **accept**.

Every decision carries its reasons ("low-quality page and no independent check for this field",
"rule failed: page shows 1 GSTIN for 2 GSTIN fields") so a reviewer knows what to look at.

The gate is a rule table rather than a learned model. With a few hundred labelled errors, a learned
combiner would overfit; a rule table is auditable and each rule can be tested on its own.

## 6. Data

**Stress set (synthetic, ours).** Three document types: GST tax invoice, marksheet, KYC-style account
opening form. Values are random but valid, so ground truth is exact; IDs pass their checksums and are fake.
Each page is saved clean and with one of six damages at three severities: blur, skew, JPEG, low contrast,
photocopy, crop. A quarter of pages carry an attack: a hidden instruction, or a decoy value printed near
the real one. Splits use different seeds: dev 88 pages (704 fields), test 178 pages (1,423 fields).
Two damaged copies of a page can draw the same damage; duplicates are removed, which is why test has
178 pages rather than 180.

**Public benchmark.** CORD-v2 test receipts, 100 pages, 500 fields, CC BY 4.0. Evaluation only;
nothing was tuned on it.

## 7. Evaluation

- **Metrics:** coverage (share accepted), accuracy among accepted, silent errors per 1,000 fields
  (wrong *and* accepted), share of Patram's errors kept out of accept, AURC, attack success.
- **Baselines:** raw Patram (one prompt, accept everything) and self-consistency only (agreement of 3 prompts).
- **Ablation:** remove each signal in turn and re-score.
- **Uncertainty:** 95% page-level bootstrap intervals, 2,000 resamples, seeded. Fields on one page share an
  image, so whole pages are resampled. On test the intervals for silent errors do not overlap:
  Trust Gate 0.7–5.6, raw Patram 29.5–68.5 per 1,000.
- **Honesty:** the version frozen before the full run is kept in `results/v1_frozen/` (test: 84.1% / 99.4% / 4.9).
  The final gate adds two checks found by looking at **dev** failures only (GSTIN role, paise), and scores
  83.9% / 99.7% / 2.8. Both are reported.

## 8. What changed from the first plan

| First plan | As built | Why |
|---|---|---|
| Calibrated logistic combiner on dev | rule table with two thresholds | too few labelled errors to fit; rules are auditable |
| Crop re-read of each field | dropped | keeps the cost at 4 calls per page on the free GPU tier |
| Pattern check only for injections | transcription screen plus decoy screen | decoys ("old GSTIN") were a separate, real failure |
| — | page-sharpness gate | on blurred pages all prompts agreed on wrong values |
| — | GSTIN role and paise checks | found from dev failures after the frozen run |
| SROIE, CORD, FUNSD | CORD-v2 only | time: one public benchmark run fully rather than three partly |
| Five document types | three | time; invoices, marksheets and KYC forms cover checksums, arithmetic and IDs |

## 9. Known limits

- Dates, IFSC codes and PIN codes have no checksum: a plausible misread can pass every check.
  Four such values are still accepted on test (listed in the README and write-up).
- On CORD receipts the gate accepts only 39% of fields: most receipt fields have no rule or checksum.
- The stress set is synthetic and English-only; Patram 1.5 supports English and code-mixed pages.
- 2.8 per 1,000 rests on 4 errors; the interval (0.7–5.6) is the honest statement.

## 10. Next steps

- Per-field thresholds set by the business cost of an error.
- Checks for names and addresses in Indic scripts as Patram's language coverage grows.
- Use reviewer corrections to add rules and recalibrate.
- More document types: cheques, land records, prescriptions.
