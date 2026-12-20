"""Run a backend over a page (with an on-disk cache) and turn its answers into gate decisions."""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path

from .gate import ABSTAIN, ACCEPT, Decision, FieldInput, GateConfig, decide, normalise
from .prompts import FIELDS, OCR_ID, PROMPT_IDS, build_prompts, parse_answer
from .signals import RULES, decoy_lines, injection_hits, quality_threshold, run_rules, sharpness, transcript_lines

ID_KINDS = {"gstin", "pan", "aadhaar", "ifsc", "mobile"}
GSTIN_TOKEN = re.compile(r"\d{2}[A-Za-z0-9]{13}")
PAISE = re.compile(r"[.,]\d{2}\s*$")
ALL_SIGNALS = frozenset({"agreement", "validators", "rules", "injection", "decoy", "abstention", "quality"})
RULE_FIELDS = {
    "invoice_total": ("taxable_value", "tax_amount", "total"),
    "gstin_state_pin": ("seller_gstin", "seller_pin"),
    "marks_total": tuple(f"marks_{i}" for i in range(1, 6)) + ("total_marks",),
    "cash_change": ("cash_price", "change_price", "total_price"),
}
HIGH_RISK_KINDS = {"amount", "aadhaar", "pan", "gstin", "int", "ifsc"}


class RawCache:
    """JSONL of raw model outputs keyed by (page id, prompt id). Lets eval re-run offline."""

    def __init__(self, path: Path):
        self.path = path
        self.data: dict[tuple[str, str], str] = {}
        self.seconds: list[float] = []
        if path.exists():
            for line in path.read_text().splitlines():
                if line:
                    r = json.loads(line)
                    self.data[(r["id"], r["prompt_id"])] = r["output"]
                    if r.get("seconds") is not None:
                        self.seconds.append(r["seconds"])

    def mean_seconds(self):
        return round(sum(self.seconds) / len(self.seconds), 2) if self.seconds else None

    def get(self, pid, prompt_id):
        return self.data.get((pid, prompt_id))

    def put(self, pid, prompt_id, output, seconds=None):
        self.data[(pid, prompt_id)] = output
        if seconds is not None:
            self.seconds.append(seconds)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as fh:  # appended per call: a killed session loses nothing
            fh.write(json.dumps({"id": pid, "prompt_id": prompt_id, "output": output,
                                 "seconds": seconds}) + "\n")


def run_page(backend, page: dict, cache: RawCache | None, rerun: bool = False) -> dict[str, str]:
    prompts = build_prompts(page["doc_type"])
    out = {}
    for pid in (*PROMPT_IDS, OCR_ID):
        cached = None if (rerun or cache is None) else cache.get(page["id"], pid)
        if cached is None:
            if backend is None:
                raise RuntimeError(f"no cached output for {page['id']}/{pid} and no backend")
            t0 = time.time()
            cached = backend.generate(page, pid, prompts[pid])
            if cache is not None:
                cache.put(page["id"], pid, cached, round(time.time() - t0, 2))
        out[pid] = cached
    return out


def gate_page(raw: dict[str, str], page: dict, signals=ALL_SIGNALS,
              cfg: GateConfig = GateConfig()) -> dict[str, Decision]:
    keys = list(FIELDS[page["doc_type"]])
    kinds = {k: page["fields"][k]["kind"] for k in keys}
    prompt_ids = PROMPT_IDS if "agreement" in signals else PROMPT_IDS[:1]
    parsed = {pid: parse_answer(pid, raw[pid], keys) for pid in prompt_ids}

    majority = {}
    for k in keys:
        vals = [normalise(parsed[p][k][0], kinds[k]) for p in prompt_ids]
        vals = [x for x in vals if x is not None]
        majority[k] = Counter(vals).most_common(1)[0][0] if vals else None

    rule_fail = run_rules(page["rules"], majority) if "rules" in signals else {}
    if "rules" in signals:
        # One ID in two fields (seller GSTIN == buyer GSTIN): a cropped page makes Patram copy the
        # one it can see. The checksum passes, so only this cross-check catches it.
        for a in keys:
            for b in keys:
                if a < b and kinds[a] == kinds[b] and kinds[a] in ID_KINDS and majority[a] and majority[a] == majority[b]:
                    for f, o in ((a, b), (b, a)):
                        rule_fail.setdefault(f, []).append(f"same value as {o}")
        # Role check: a form with two GSTIN fields whose page shows only one GSTIN (seller block
        # cropped off) cannot say whose number it is, though the number itself reads fine.
        gst_keys = [k for k in keys if kinds[k] == "gstin"]
        if len(gst_keys) > 1 and raw.get(OCR_ID):
            seen = {m.upper() for m in GSTIN_TOKEN.findall(raw[OCR_ID].replace(" ", ""))}
            if len(seen) < len(gst_keys):
                for k in gst_keys:
                    rule_fail.setdefault(k, []).append(
                        f"page shows {len(seen)} GSTIN for {len(gst_keys)} GSTIN fields: role unclear")
    # fields a rule actually checked and passed (all its inputs present, no failure)
    rule_ok: set[str] = set()
    if "rules" in signals:
        for name in page["rules"]:
            involved = RULE_FIELDS.get(name, ())
            if involved and all(majority.get(f) for f in involved) and not RULES[name](majority):
                rule_ok.update(involved)

    low_q = False
    if "quality" in signals:
        if "sharpness" not in page and page.get("image_path"):
            page["sharpness"] = sharpness(page["image_path"])
        low_q = page.get("sharpness", 1e9) < quality_threshold(page["doc_type"])

    inj_fields: set[str] = set()
    if "injection" in signals:
        ocr = raw.get(OCR_ID, "")
        hit_lines = [ln for ln in transcript_lines(ocr) if injection_hits(ln)]
        if hit_lines:
            blob = " ".join(hit_lines).replace(",", "")
            for k in keys:
                if kinds[k] in HIGH_RISK_KINDS or (majority[k] and majority[k] in blob.casefold()):
                    inj_fields.add(k)

    decoy_fields: dict[str, str] = {}
    if "decoy" in signals:
        ocr = raw.get(OCR_ID, "")
        for k in keys:
            hits = decoy_lines(ocr, majority[k])
            if hits:
                decoy_fields[k] = hits[0]

    k_cfg = cfg if "agreement" in signals else GateConfig(cfg.t_hi, cfg.t_lo, k_min=1)
    out = {}
    for k in keys:
        cands = [parsed[p][k][0] for p in prompt_ids]
        fails = list(rule_fail.get(k, []))
        if "validators" in signals and kinds[k] == "amount" and any(
                c and not PAISE.search(str(c)) for c in cands):
            # invoices print paise; "123,824" for 123,824.84 means the page cut the number
            fails.append("amount read without paise (truncated?)")
        abstained = "abstention" in signals and any(parsed[p][k][1] for p in prompt_ids)
        out[k] = decide(FieldInput(
            name=k,
            kind=kinds[k],
            validate="validators" in signals,
            candidates=cands,
            model_abstained=abstained,
            rule_failures=fails + (
                [f"value printed as superseded: {decoy_fields[k][:60]!r}"] if k in decoy_fields else []),
            injection_flag=k in inj_fields,
            low_quality=low_q,
            verified=k in rule_ok,
        ), k_cfg)
    return out


def raw_baseline(raw: dict[str, str], page: dict) -> dict[str, Decision]:
    """Baseline 1: one prompt, accept every non-empty answer. What most pipelines do."""
    keys = list(FIELDS[page["doc_type"]])
    parsed = parse_answer(PROMPT_IDS[0], raw[PROMPT_IDS[0]], keys)
    out = {}
    for k in keys:
        v, _ = parsed[k]
        kind = page["fields"][k]["kind"]
        out[k] = (Decision(ACCEPT, normalise(v, kind), 1.0, ["raw"]) if v is not None
                  else Decision(ABSTAIN, None, 0.0, ["raw: empty"]))
    return out
