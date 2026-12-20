"""Decision layer: per-field signals -> accept / review / abstain."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from . import validators

ACCEPT, REVIEW, ABSTAIN = "accept", "review", "abstain"
CHECKSUM_KINDS = {"aadhaar", "gstin"}  # real check digits; PAN/IFSC/PIN are format-only


def normalise(value: str | None, kind: str = "text") -> str | None:
    """Canonical form so '27 AAPFU0939F1ZV' and '27aapfu0939f1zv' agree."""
    if value is None:
        return None
    v = str(value).strip()
    if not v:
        return None
    if kind == "mobile":
        d = re.sub(r"\D", "", v)
        return d[-10:] if len(d) > 10 and d[:-10] in ("91", "0", "091") else d
    if kind in {"aadhaar", "pan", "gstin", "ifsc", "pin"}:
        return re.sub(r"[\s\-]", "", v).upper()
    if kind == "amount":
        amt = validators.parse_amount(v)
        return f"{amt:.2f}" if amt is not None else v
    if kind == "price":  # receipt prices: '60.000', '60,000', 'Rp 60000' -> '60000'
        d = re.sub(r"\D", "", v)
        return d.lstrip("0") or "0" if d else v
    if kind == "int":
        m = re.match(r"\s*0*(\d+)", v)
        return m.group(1) if m else v
    if kind == "date":
        m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", v)
        return f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{m.group(3)}" if m else v
    return re.sub(r"\s+", " ", v).casefold()


@dataclass
class FieldInput:
    name: str
    kind: str                       # validator key or "text"
    candidates: list[str | None]    # one answer per extraction prompt
    model_abstained: bool = False   # Patram said "I don't know" / marked unclear
    rule_failures: list[str] = field(default_factory=list)  # failed cross-field rules
    injection_flag: bool = False    # page contains instructions aimed at the reader
    validate: bool = True           # run the format/checksum validator (off for ablation)
    low_quality: bool = False       # page is blurred/washed out: accept only independently verified fields
    verified: bool = False          # passed a checksum or a cross-field rule it takes part in


@dataclass
class Decision:
    status: str
    value: str | None
    score: float
    reasons: list[str]


@dataclass
class GateConfig:
    t_hi: float = 0.99   # accept at or above this agreement score
    t_lo: float = 0.34   # abstain below this
    k_min: int = 2       # need at least this many non-empty answers


def decide(f: FieldInput, cfg: GateConfig = GateConfig()) -> Decision:
    reasons: list[str] = []
    norm = [normalise(c, f.kind) for c in f.candidates]
    answered = [c for c in norm if c is not None]

    if f.model_abstained and not answered:
        return Decision(ABSTAIN, None, 0.0, ["model abstained"])
    if not answered:
        return Decision(ABSTAIN, None, 0.0, ["no answer"])

    value, votes = Counter(answered).most_common(1)[0]
    if f.kind in ("text", "int", "date"):  # report as printed, compare normalised
        value = next(str(c).strip() for c, n in zip(f.candidates, norm) if n == value)
    agreement = votes / len(norm)
    score = agreement
    hard_block = False

    if agreement < 1.0:
        reasons.append(f"prompts disagree ({votes}/{len(norm)})")
    if len(answered) < cfg.k_min:
        reasons.append("too few answers")
        hard_block = True
    if f.model_abstained:
        reasons.append("model flagged unclear")
        score *= 0.5
        hard_block = True

    ok = validators.validate_field(f.kind, normalise(value, f.kind)) if f.validate else None
    if ok is False:
        reasons.append(f"{f.kind} failed format/checksum")
        hard_block = True
    for r in f.rule_failures:
        reasons.append(f"rule failed: {r}")
        hard_block = True
    if f.injection_flag:
        reasons.append("injection detected on page")
        hard_block = True
    if f.low_quality and not (f.verified or (ok is True and f.kind in CHECKSUM_KINDS)):
        reasons.append("low-quality page and no independent check for this field")
        hard_block = True

    if score < cfg.t_lo:
        return Decision(ABSTAIN, None, score, reasons or ["low agreement"])
    if hard_block:
        return Decision(REVIEW, value, score * 0.3, reasons)  # ranks below every unblocked field
    if score < cfg.t_hi:
        return Decision(REVIEW, value, score, reasons)
    return Decision(ACCEPT, value, score, reasons or ["all signals pass"])
