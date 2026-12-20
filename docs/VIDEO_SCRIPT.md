# Video script (target 2:50, hard limit 3:00)

Record the screen with QuickTime (File > New Screen Recording) and speak over it. One take per
scene is fine; join them in iMovie or upload one long take. Open these tabs first:

1. `docs/demo/index.html` (double-click it, opens in the browser)
2. `docs/figures/risk_coverage_test.png`
3. https://github.com/neevmodh/trust-gate (README)
4. A terminal in the repo folder with the venv active

---

**0:00-0:20 · Problem** (show the README top)

> "Back offices in India read GST invoices, marksheets and KYC forms with document AI.
> The dangerous answer is not 'I don't know'. It is a wrong answer that looks right: a GSTIN
> with one letter dropped, a birth year of 1990 instead of 1960. That goes straight into tax
> and bank records. Track 3 asks: which of Patram's answers can we use without a person checking?"

**0:20-0:55 · Approach** (scroll to the signal table in the README)

> "Patram 1.5 reads every page with three differently worded prompts, using its own trained
> key-value and OCR 3.0 phrasings, plus one full transcription. Trust Gate then gives each field
> accept, review or abstain. It checks if the prompts agree, runs Aadhaar and GSTIN checksums,
> cross-field rules like taxable plus tax equals total, screens the transcription for hidden
> instructions and 'old GSTIN' decoys, and measures page sharpness. A field that fails any hard
> check is never auto-accepted."

**0:55-1:45 · Demo** (the demo page; scroll slowly, pause on each)

The page holds 7 chosen test pages, in this order: clean invoice, blurred KYC form, clean
marksheet, decoy attack, injection attack, cropped KYC form (shows one real silent error),
cropped invoice. Talk over these three:

* a clean invoice: "Clean page: every field accepted, all correct."
* `blur3`: "Heavy blur. Raw Patram read this birth year wrong, with all three prompts agreeing.
  Agreement alone would accept it. The page-quality gate sends it to review." Point at the
  red ✗ and the green 'caught'.
* `crop3` invoice: "The seller block is cut off. Patram put the buyer's GSTIN in the seller
  field. The checksum passes, because it is a real GSTIN. Our role check notices the page shows
  one GSTIN for two GSTIN fields and sends it to review."

**1:45-2:25 · Results** (the risk-coverage chart, then the README results table)

> "On 1,423 test fields read by Patram, raw Patram lets through 48 wrong answers per thousand.
> Trust Gate lets through 2.8, seventeen times fewer, while still accepting 84 percent of fields
> automatically. On the public CORD receipt benchmark, silent errors fall from 106 to 16 per
> thousand. Every number re-runs from the committed Patram outputs with one command, no GPU."

Switch to the terminal and run (takes about 10 seconds):

```
python -m trustgate.eval --split test --backend cache
```

**2:25-2:50 · Failures and honesty** (`docs/RESULTS.md`, scroll to "Silent errors left")

> "Four errors still get through: confident misreads of dates, an IFSC and a PIN, fields with no
> checksum. Our hidden-instruction attacks never fooled Patram at all, so that screen only cost
> coverage here. And we froze a version before the full run: it scored 4.9 per thousand, and we
> report both. Code, data and outputs are public. Thank you."
