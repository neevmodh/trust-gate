# Trust Gate: zero silent errors for Patram 1.5

Patram Innovision Hackathon by BharatGen · Track 3, Zero silent errors · Neev Modh (Nirma University)
Code and data: https://github.com/neevmodh/trust-gate

## Problem

An Indian back office that reads GST invoices, marksheets or KYC forms with a document model needs to
know **which answers it can use without a person checking them**. A wrong answer that looks right (a
GSTIN with one letter dropped, a birth year of 1990 instead of 1960) is worse than no answer: it flows
silently into tax filings and bank records. Accuracy alone does not solve this. We need every field to
come with a decision, and we need to measure how often an accepted field is wrong.

## Approach

Patram 1.5 reads the page. Trust Gate gives each extracted field one status:
**accept** (use it), **review** (send to a person) or **abstain** (no usable answer).

| Signal | What it catches | Patram calls |
|---|---|---|
| Agreement of 3 differently worded prompts (Patram's trained key-value and OCR 3.0 phrasings) | unstable reads | 3 |
| Checksums and formats: Aadhaar (Verhoeff), GSTIN (mod-36), PAN, IFSC, PIN, mobile, dates | plausible misreads | 0 |
| Cross-field rules: taxable + tax = total, GSTIN state matches PIN zone, marks sum, cash − change = total | values readable alone but inconsistent | 0 |
| Injection screen on Patram's own transcription | instructions hidden in the page | 1 |
| Decoy screen: value printed on an "old / previous / cancelled" line | right-looking wrong value | 0 |
| Patram's abstention ("does not contain", null) | fields Patram itself doubts | 0 |
| Page sharpness, relative to clean pages of the same type | blurred or washed-out pages | 0 |

A field that fails a checksum, a rule, the injection or decoy screen is never accepted. On a
low-quality page only fields with an independent check (checksum or passing rule) are accepted.
Every threshold is set without test data: sharpness from dev images and CORD *validation* images.

## Evaluation

* **Own stress set:** synthetic GST invoices, marksheets and KYC forms with exact ground truth and
  fake, checksum-valid IDs. Each page clean and with blur, skew, JPEG, low contrast, photocopy or
  crop at three severities. A quarter carry an attack: hidden instruction or decoy value.
  Dev and test use different seeds.
* **Public benchmark:** CORD-v2 test receipts (CC-BY-4.0), evaluation only. Fields absent from a
  receipt must be abstained.
* **Baselines:** raw Patram (one prompt, accept every answer) and self-consistency only; plus an
  ablation that removes one signal at a time.
* **Metrics:** coverage (share auto-accepted), accuracy among accepted, silent errors per 1,000
  fields, share of Patram's errors kept out of accept, AURC, attack success.

## Results

RESULTS_TABLE

## What failed, and what we learned

FAILURES

## Next steps

* Crop-and-re-read for fields with no checksum (names, dates), using OCR 3.0 region prompts.
* A learned combiner over the signals, calibrated on a larger dev set.
* Real, permitted scans (e.g. public-domain government forms) and Indian-language pages.
