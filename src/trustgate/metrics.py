"""Selective-prediction metrics. A 'record' is one field: was it accepted, was it right."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Record:
    accepted: bool   # gate said accept
    correct: bool    # value equals ground truth
    score: float = 1.0  # gate confidence, used for risk-coverage sweeps


def summarize(records: list[Record]) -> dict:
    n = len(records)
    acc = [r for r in records if r.accepted]
    wrong_acc = [r for r in acc if not r.correct]
    wrong_all = [r for r in records if not r.correct]
    return {
        "fields": n,
        "coverage": len(acc) / n if n else 0.0,
        "accuracy_accepted": (1 - len(wrong_acc) / len(acc)) if acc else None,
        "silent_errors_per_1000": 1000 * len(wrong_acc) / n if n else 0.0,
        "raw_accuracy": (1 - len(wrong_all) / n) if n else None,
        "errors_caught": (
            1 - len(wrong_acc) / len(wrong_all) if wrong_all else None
        ),  # share of wrong fields kept out of 'accept'
    }


def risk_coverage(records: list[Record]) -> list[tuple[float, float]]:
    """(coverage, risk) points: accept the top-k by score for every k. Risk = error rate among accepted."""
    order = sorted(records, key=lambda r: -r.score)
    pts, errs = [], 0
    for i, r in enumerate(order, 1):
        errs += (not r.correct)
        pts.append((i / len(order), errs / i))
    return pts


def aurc(records: list[Record]) -> float:
    """Area under the risk-coverage curve. Lower is better."""
    pts = risk_coverage(records)
    return sum(risk for _, risk in pts) / len(pts) if pts else 0.0
