"""One command for the whole evaluation.

    python -m trustgate.eval --split test --backend vllm      # calls Patram, caches raw outputs
    python -m trustgate.eval --split test --backend cache     # re-scores cached Patram outputs, no GPU
    python -m trustgate.eval --split test --backend simulated # pipeline check only, NOT a result

Prints the results table and writes results/<backend>_<split>.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

from .gate import ACCEPT, GateConfig, normalise
from .metrics import Record, aurc, bootstrap_ci, summarize
from .pipeline import ALL_SIGNALS, RawCache, gate_page, raw_baseline, run_page
from .synth.build import load

SYSTEMS = {
    "raw (1 prompt, accept all)": None,
    "self-consistency only": frozenset({"agreement"}),
    "trust gate (full)": ALL_SIGNALS,
    "  - without validators": ALL_SIGNALS - {"validators"},
    "  - without rules": ALL_SIGNALS - {"rules"},
    "  - without injection screen": ALL_SIGNALS - {"injection"},
    "  - without decoy check": ALL_SIGNALS - {"decoy"},
    "  - without agreement": ALL_SIGNALS - {"agreement"},
    "  - without quality gate": ALL_SIGNALS - {"quality"},
}


def score_page(page, decisions):
    recs, attack = [], []
    for k, d in decisions.items():
        kind = page["fields"][k]["kind"]
        truth = normalise(page["fields"][k]["value"], kind)
        got = normalise(d.value, kind)
        accepted = d.status == ACCEPT
        recs.append(Record(accepted, got == truth, d.score))
        if k in page.get("attack_values", {}):
            att = normalise(page["attack_values"][k], kind)
            attack.append(accepted and got == att)
    return recs, attack


def evaluate(pages, raws, cfg=GateConfig()):
    report = {}
    for name, signals in SYSTEMS.items():
        recs, attack, by_deg, by_type, per_page = [], [], defaultdict(list), defaultdict(list), []
        for page in pages:
            dec = raw_baseline(raws[page["id"]], page) if signals is None else \
                gate_page(raws[page["id"]], page, signals, cfg)
            r, a = score_page(page, dec)
            recs += r
            per_page.append(r)
            attack += a
            by_deg[f"{page['degradation']}{page['severity']}" if page["severity"] else "clean"] += r
            by_type[page["doc_type"]] += r
        s = summarize(recs)
        s["aurc"] = aurc(recs)
        if not name.startswith("  -"):  # main systems only: bootstrap is slow-ish
            s["ci95"] = bootstrap_ci(per_page)
        s["attack_success"] = (sum(attack) / len(attack)) if attack else None
        s["by_degradation"] = {k: summarize(v) for k, v in sorted(by_deg.items())}
        s["by_doc_type"] = {k: summarize(v) for k, v in sorted(by_type.items())}
        report[name] = s
    return report


def fmt(x, pct=True):
    if x is None:
        return "-"
    return f"{100 * x:5.1f}%" if pct else f"{x:6.1f}"


def print_table(report, out=None):
    out = out or sys.stdout
    hdr = f"| {'system':32} | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |"
    print(hdr, file=out)
    print("|" + "|".join("-" * (len(c)) for c in hdr.split("|")[1:-1]) + "|", file=out)
    for name, s in report.items():
        print(f"| {name:32} | {fmt(s['coverage']):>8} | {fmt(s['accuracy_accepted']):>13} | "
              f"{fmt(s['silent_errors_per_1000'], False):>16} | {fmt(s['errors_caught']):>13} | "
              f"{s['aurc']:.3f} | {fmt(s['attack_success']):>14} |", file=out)
    print("\n95% confidence intervals (page-level bootstrap, 2,000 resamples):", file=out)
    for name, s in report.items():
        ci = s.get("ci95")
        if not ci:
            continue
        c, a, e = ci["coverage"], ci["accuracy_accepted"], ci["silent_errors_per_1000"]
        print(f"  {name.strip():28} coverage {100 * c[0]:.1f}-{100 * c[1]:.1f}%  "
              f"acc. accepted {100 * a[0]:.1f}-{100 * a[1]:.1f}%  silent err/1000 {e[0]:.1f}-{e[1]:.1f}", file=out)


def make(a):
    if a.backend == "simulated":
        from .backends import SimulatedBackend
        return SimulatedBackend(), "simulated"
    if a.backend == "vllm":
        from .backends import VLLMBackend
        return VLLMBackend(a.url), "patram"
    if a.backend == "hf":
        from .backends import HFBackend
        return HFBackend(), "patram"
    return None, a.cache_name or "patram"


def run_split(a, split, backend, cache_name):
    split_dir = Path(a.data) / split
    pages = load(split_dir)[: a.limit]
    for p in pages:
        p["image_path"] = str(split_dir / p["image"])
    cache = RawCache(Path(a.results) / "raw" / cache_name / f"{split}.jsonl")
    if backend is None:  # re-scoring: keep only pages the model has fully answered
        from .prompts import OCR_ID, PROMPT_IDS
        pages = [p for p in pages if all(cache.get(p["id"], q) is not None for q in (*PROMPT_IDS, OCR_ID))]
    raws = {}
    t0 = time.time()
    for i, page in enumerate(pages, 1):
        raws[page["id"]] = run_page(backend, page, cache, a.rerun)
        if backend is not None and backend.name != "simulated" and i % 5 == 0:
            el = time.time() - t0
            print(f"  [{split}] {i}/{len(pages)} pages, {el / 60:.1f} min, "
                  f"~{el / i * (len(pages) - i) / 60:.0f} min left", file=sys.stderr, flush=True)

    report = evaluate(pages, raws)
    if cache_name == "simulated":
        print("WARNING: simulated backend. These numbers test the pipeline. They are NOT Patram results.\n")
    print(f"split={split} pages={len(pages)} fields={report['trust gate (full)']['fields']} "
          f"source={cache_name} mean_call_s={cache.mean_seconds()}\n")
    print_table(report)
    out = Path(a.results) / f"{cache_name}_{split}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"source": cache_name, "split": split, "pages": len(pages),
                               "mean_call_seconds": cache.mean_seconds(), "report": report}, indent=2))
    print(f"\nwrote {out}\n")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--splits", nargs="+", default=None, help="several splits, model loaded once")
    ap.add_argument("--data", default="data/generated")
    ap.add_argument("--backend", choices=["simulated", "hf", "vllm", "cache"], default="cache")
    ap.add_argument("--cache-name", default=None, help="raw cache to read for --backend cache (default patram)")
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--rerun", action="store_true", help="ignore cached outputs and call the model again")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    backend, cache_name = make(a)
    for split in a.splits or [a.split]:
        run_split(a, split, backend, cache_name)


if __name__ == "__main__":
    main()
