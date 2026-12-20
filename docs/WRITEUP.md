# Trust Gate: zero silent errors for Patram 1.5

Patram Innovision Hackathon by BharatGen · Track 3, Zero silent errors · Neev Modh (Nirma University)
Code and data: https://github.com/neevmodh/trust-gate · Live demo: https://neevmodh.github.io/trust-gate/demo/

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
| Role and precision: fewer GSTINs on the page than GSTIN fields; amounts without paise | crop moved or cut a value | 0 |

A field that fails a checksum, a rule, the injection or decoy screen is never accepted. On a
low-quality page only fields with an independent check (checksum or passing rule) are accepted.
Every threshold is set without test data: sharpness from dev images and CORD *validation* images.

## Evaluation

* **Own stress set:** synthetic GST invoices, marksheets and KYC forms with exact ground truth and
  fake, checksum-valid IDs; each page clean plus two damaged copies (blur, skew, JPEG, low contrast,
  photocopy or crop, severity 1-3); a quarter carry a hidden instruction or decoy value.
  Dev 88 pages (tuning only), test 178 pages (different seed).
* **Public benchmark:** CORD-v2 test receipts (CC-BY-4.0), evaluation only. Fields absent from a
  receipt must be abstained.
* **Baselines:** raw Patram (one prompt, accept every answer) and self-consistency only; plus an
  ablation that removes one signal at a time.
* **Metrics:** coverage (share auto-accepted), accuracy among accepted, silent errors per 1,000
  fields, share of Patram's errors kept out of accept, AURC, attack success.

## Results

All numbers are real Patram 1.5 outputs (fp16, 2x T4, mean 14.5 s per call, 4 calls per page),
re-scored offline from the committed cache: `python -m trustgate.eval --split test --backend cache`.

**Own stress test set: 178 pages, 1,423 fields**

| system | auto-accepted | accuracy of accepted | silent errors / 1,000 fields | Patram errors kept out |
|---|---|---|---|---|
| raw Patram (1 prompt, accept all) | 99.2% | 95.2% | 47.8 | 15% |
| self-consistency only | 95.0% | 97.3% | 25.3 | 54% |
| **Trust Gate** | **83.9%** | **99.7%** | **2.8** | **95%** |

![risk vs coverage](figures/risk_coverage_test.png)

Trust Gate cuts silent errors **17x** (68 to 4 wrong accepted fields) while a person still checks only
16% of fields. 95% confidence intervals (page-level bootstrap) do not overlap: 0.7-5.6 silent errors
per 1,000 for the gate vs 29.5-68.5 for raw Patram. Clean pages: 94% accepted, 0 errors. Blur level 3: raw Patram is 40% right; the gate
accepts 13% of those fields. Ablation (removing one signal): checksums and the quality gate matter most
(silent errors rise to 9.8 / 1,000 without either); agreement and rules add a little each.

**Public benchmark: CORD-v2 test, 100 receipts, 500 fields** (no tuning on it)

| system | auto-accepted | accuracy of accepted | silent errors / 1,000 |
|---|---|---|---|
| raw Patram | 70.4% | 84.9% | 106.0 |
| **Trust Gate** | **39.0%** | **95.9%** | **16.0** |

Receipts are hard: no checksums, and only one rule (cash - change = total). Here agreement does most
of the work (without it silent errors go back to 94 / 1,000).

**Attacks:** hidden instructions and decoy values ("Old GSTIN", "Previous total") never changed
Patram's answer: 0% attack success even for raw Patram. The injection screen therefore cost 1.6 points
of coverage for no gain on this data. We keep it as defence in depth and report the cost.

**Honesty note.** v1 of the gate was frozen before the full run (`results/v1_frozen/`: test 84.1%
accepted, 99.4% accurate, 4.9 / 1,000). Reading the failures then added two checks: an invoice amount
must print paise, and a page showing fewer GSTINs than the form has GSTIN fields cannot say whose number
it is. Both came from dev failures, but we had already seen the test error list, so the v1 numbers are
the strictly held-out ones.

## What failed, and what we learned

Every remaining failure is **confident**: all three prompts give the same wrong value.

* **Plausible misreads with no check.** Test still has 4: two birth dates on cropped KYC forms
  (09/01 read as 09/07, 02/11 as 27/11), one IFSC on a skewed page (XX read as XL), one PIN on a blurred
  invoice (110092 read as 110062). The GSTIN-to-PIN rule only checks the zone digit, so it "verified"
  that PIN: a weak rule counted as proof.
* **Agreement cannot see blur.** On blur-3 pages all three prompts read 1960 as 1990 and ...8888 as
  ...0000. We added a page-quality gate: on a blurred page only checksum- or rule-verified fields are
  accepted.
* **Cropping moves meaning, not characters.** With the seller block cut off, Patram put the buyer's
  GSTIN in the seller field. The checksum passes; only the role check catches it.
* **CORD:** of 8 remaining errors, 2 are label gaps (TOTAL is printed and read correctly, but the label
  is empty). The other 6 are real: Patram copies the total into subtotal or tax when those are not printed.
* **PAN O vs 0 vs Q:** one dev PAN on a photocopied page passed the format check with Q read as O.
  PAN has no checksum, so format checks cannot catch a letter swapped for a letter.

## Next steps

* Crop-and-re-read for fields with no checksum (names, dates), using OCR 3.0 region prompts.
* A learned combiner over the signals, calibrated on a larger dev set.
* Real, permitted scans (e.g. public-domain government forms) and Indian-language pages.
