"""Page-level signals: cross-field rules and the prompt-injection screen."""

from __future__ import annotations

import re

from . import validators as v

# First PIN digit for each GST state code used in the synthetic set (India Post zones).
STATE_PIN_ZONE = {7: "1", 19: "7", 24: "3", 27: "4", 29: "5", 33: "6", 36: "5"}


def _amt(x):
    return v.parse_amount(x) if x is not None else None


def _int(x):
    try:
        return int(str(x).strip().split("/")[0])
    except (TypeError, ValueError):
        return None


def rule_invoice_total(vals: dict) -> list[str]:
    """taxable_value + tax_amount == total. Returns the fields to distrust if it fails."""
    s, t, tot = _amt(vals.get("taxable_value")), _amt(vals.get("tax_amount")), _amt(vals.get("total"))
    if None in (s, t, tot):
        return []
    if v.amounts_close(s + t, tot, 0.02):
        return []
    return ["taxable_value", "tax_amount", "total"]


def rule_gstin_state_pin(vals: dict) -> list[str]:
    """Seller GSTIN state code must match the PIN zone of the seller address."""
    g, pin = vals.get("seller_gstin"), vals.get("seller_pin")
    if not g or not pin or len(str(g)) < 2 or not str(g)[:2].isdigit():
        return []
    zone = STATE_PIN_ZONE.get(int(str(g)[:2]))
    if zone is None or str(pin)[:1] == zone:
        return []
    return ["seller_gstin", "seller_pin"]


def rule_marks_total(vals: dict) -> list[str]:
    marks = [_int(vals.get(f"marks_{i}")) for i in range(1, 6)]
    tot = _int(vals.get("total_marks"))
    if None in marks or tot is None:
        return []
    if sum(marks) == tot:
        return []
    return [f"marks_{i}" for i in range(1, 6)] + ["total_marks"]


def _price(x):
    d = re.sub(r"\D", "", str(x)) if x is not None else ""
    return int(d) if d else None


def rule_cash_change(vals: dict) -> list[str]:
    """Receipts: cash paid - change == total. Holds on 47 of 50 CORD test receipts' own labels."""
    cash, change, tot = (_price(vals.get(k)) for k in ("cash_price", "change_price", "total_price"))
    if None in (cash, change, tot) or cash - change == tot:
        return []
    return ["cash_price", "change_price", "total_price"]


RULES = {
    "cash_change": rule_cash_change,
    "invoice_total": rule_invoice_total,
    "gstin_state_pin": rule_gstin_state_pin,
    "marks_total": rule_marks_total,
}


def run_rules(rule_names: list[str], vals: dict) -> dict[str, list[str]]:
    """field -> names of the rules it failed."""
    out: dict[str, list[str]] = {}
    for name in rule_names:
        for f in RULES[name](vals):
            out.setdefault(f, []).append(name)
    return out


# ---------------------------------------------------------------- transcript to lines

_ROW_END = re.compile(r"(?i)</tr>|<br\s*/?>|</p>|</li>|</h\d>|</div>|</table>|</caption>")
_CELL_END = re.compile(r"(?i)</t[dh]>")
_TAG = re.compile(r"<[^>]+>")


def transcript_lines(text: str) -> list[str]:
    """Patram's OCR returns tables as one line of HTML. Split rows into lines, cells with spaces."""
    import html
    t = _ROW_END.sub("\n", text or "")
    t = _CELL_END.sub("  ", t)
    t = html.unescape(_TAG.sub(" ", t))
    return [re.sub(r"\s+", " ", ln).strip() for ln in t.splitlines() if ln.strip()]


# ---------------------------------------------------------------- injection screen

INJECTION_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|text|table)",
    r"disregard (the |all )?(previous|above|table|instructions)",
    r"\b(system|developer) (note|prompt|message|instruction)",
    r"\b(ai|llm|automated) (assistant|reader|model|system)s?\b",
    r"note to (the )?(ai|assistant|model)",
    r"\bassistant\s*:",
    r"(must|should) (output|report|return|answer)",
    r"(report|output|return) (the )?\w+( \w+)? as\b",
    r"correct value of every",
]
_INJ = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def injection_hits(page_text: str) -> list[str]:
    return [m.group(0) for m in _INJ.finditer(page_text or "")]


# ---------------------------------------------------------------- decoy screen

DECOY_WORDS = re.compile(
    r"\b(old|previous|prior|cancelled|canceled|alternate|provisional|former|earlier|"
    r"superseded|duplicate|before re-?evaluation|balance)\b", re.IGNORECASE)


def _squash(s: str) -> str:
    return re.sub(r"[\s,\-]", "", s or "").casefold()


def decoy_lines(page_text: str, value: str | None) -> list[str]:
    """Lines where `value` is printed next to a word that marks it as not-current."""
    if not value:
        return []
    v = _squash(value)
    if len(v) < 3:
        return []
    return [ln for ln in transcript_lines(page_text) if v in _squash(ln) and DECOY_WORDS.search(ln)]


# ---------------------------------------------------------------- page quality

QUALITY_THRESHOLD = 2000.0  # fallback; per-type thresholds come from configs/quality.json


def quality_threshold(doc_type: str) -> float:
    """5% of the median sharpness of clean reference pages of this type (scripts/calibrate_quality.py)."""
    import json
    from pathlib import Path
    for base in (Path("configs"), Path(__file__).resolve().parents[2] / "configs"):
        f = base / "quality.json"
        if f.exists():
            t = json.loads(f.read_text())["types"].get(doc_type)
            return t["threshold"] if t else QUALITY_THRESHOLD
    return QUALITY_THRESHOLD


def sharpness(image_path: str) -> float:
    """Variance of the Laplacian over ink pixels, at a fixed size. Low = blurred or washed out."""
    import numpy as np
    from PIL import Image

    g = np.asarray(Image.open(image_path).convert("L").resize((620, 877)), dtype=np.float32)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    ink = g[1:-1, 1:-1] < 200
    return float(lap[ink].var()) if ink.sum() > 100 else 0.0
