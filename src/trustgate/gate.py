"""Decision layer: per-field signals -> accept / review / abstain."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from . import validators

ACCEPT, REVIEW, ABSTAIN = "accept", "review", "abstain"


def normalise(value: str | None, kind: str = "text") -> str | None:
    """Canonical form so '27 AAPFU0939F1ZV' and '27aapfu0939f1zv' agree."""
    if value is None:
        return None
    v = str(value).strip()
    if not v:
        return None
    if kind in {"aadhaar", "pan", "gstin", "ifsc", "pin", "mobile"}:
        return re.sub(r"[\s\-]", "", v).upper()
    if kind == "amount":
        amt = validators.parse_amount(v)
        return f"{amt:.2f}" if amt is not None else v
    return re.sub(r"\s+", " ", v)


@dataclass
class FieldInput:
    name: str
    kind: str                       # validator key or "text"
    candidates: list[str | None]    # one answer per extraction prompt
    model_abstained: bool = False   # Patram said "I don't know" / marked unclear
    rule_failures: list[str] = field(default_factory=list)  # failed cross-field rules
    injection_flag: bool = False    # page contains instructions aimed at the reader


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

    ok = validators.validate_field(f.kind, value)
    if ok is False:
        reasons.append(f"{f.kind} failed format/checksum")
        hard_block = True
    for r in f.rule_failures:
        reasons.append(f"rule failed: {r}")
        hard_block = True
    if f.injection_flag:
        reasons.append("injection detected on page")
        hard_block = True

    if score < cfg.t_lo:
        return Decision(ABSTAIN, None, score, reasons or ["low agreement"])
    if hard_block or score < cfg.t_hi:
        return Decision(REVIEW, value, score, reasons)
    return Decision(ACCEPT, value, score, reasons or ["all signals pass"])
