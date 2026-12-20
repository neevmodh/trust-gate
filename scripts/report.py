"""Build docs/RESULTS.md and docs/figures/*.png from cached Patram outputs. No GPU needed.

    python scripts/report.py [--source patram] [--splits test cord dev]
"""
import argparse
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from trustgate.eval import SYSTEMS, evaluate, print_table, score_page  # noqa: E402
from trustgate.gate import ACCEPT, normalise  # noqa: E402
from trustgate.metrics import risk_coverage  # noqa: E402
from trustgate.pipeline import RawCache, gate_page, raw_baseline  # noqa: E402
from trustgate.prompts import OCR_ID, PROMPT_IDS  # noqa: E402
from trustgate.synth.build import load  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--source", default="patram")
ap.add_argument("--splits", nargs="+", default=["test", "cord", "dev"])
a = ap.parse_args()

FIG = Path("docs/figures")
FIG.mkdir(parents=True, exist_ok=True)
CURVES = {"raw (1 prompt, accept all)": "#9aa0a6", "self-consistency only": "#f29900",
          "trust gate (full)": "#1a73e8"}


def pages_for(split):
    d = Path("data/generated") / split
    cache = RawCache(Path("results/raw") / a.source / f"{split}.jsonl")
    pages = []
    for p in load(d):
        p["image_path"] = str(d / p["image"])
        raw = {q: cache.get(p["id"], q) for q in (*PROMPT_IDS, OCR_ID)}
        if all(v is not None for v in raw.values()):
            pages.append((p, raw))
    return pages, cache


def pct(x):
    return "-" if x is None else f"{100 * x:.1f}%"


md = ["# Results", "",
      f"Source: real Patram 1.5 outputs in `results/raw/{a.source}/`. Regenerate with "
      "`python scripts/report.py`; re-score with `python -m trustgate.eval --split <split> --backend cache`.", ""]

for split in a.splits:
    pairs, cache = pages_for(split)
    if not pairs:
        continue
    pages = [p for p, _ in pairs]
    raws = {p["id"]: r for p, r in pairs}
    rep = evaluate(pages, raws)
    buf = io.StringIO()
    with redirect_stdout(buf):
        print_table(rep)
    full = rep["trust gate (full)"]
    md += [f"## {split}", "",
           f"{len(pages)} pages, {full['fields']} fields. Mean seconds per Patram call: {cache.mean_seconds()}.", "",
           buf.getvalue(), ""]

    # by degradation / doc type for the full gate vs raw
    for key, title in (("by_degradation", "By page condition"), ("by_doc_type", "By document type")):
        md += [f"**{title}** (raw Patram vs trust gate)", "",
               "| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |",
               "|---|---|---|---|---|---|"]
        raw_g = rep["raw (1 prompt, accept all)"][key]
        for g, s in full[key].items():
            md.append(f"| {g} | {s['fields']} | {pct(raw_g[g]['accuracy_accepted'])} | {pct(s['coverage'])} | "
                      f"{pct(s['accuracy_accepted'])} | {s['silent_errors_per_1000']:.1f} |")
        md.append("")

    # risk-coverage figure
    fig, ax = plt.subplots(figsize=(6, 4))
    for name, color in CURVES.items():
        recs = []
        for p in pages:
            dec = raw_baseline(raws[p["id"]], p) if SYSTEMS[name] is None else gate_page(raws[p["id"]], p, SYSTEMS[name])
            recs += score_page(p, dec)[0]
        s = rep[name]
        if len({r.score for r in recs}) > 1:  # a curve only means something if scores rank fields
            pts = risk_coverage(recs)
            ax.plot([c for c, _ in pts], [100 * r for _, r in pts], color=color, label=name, lw=2)
            ax.scatter([s["coverage"]], [100 * (1 - (s["accuracy_accepted"] or 0))], color=color, zorder=3, s=40)
        else:
            ax.scatter([s["coverage"]], [100 * (1 - (s["accuracy_accepted"] or 0))], color=color, zorder=3,
                       s=60, label=f"{name} (single operating point)")
    ax.set_xlabel("share of fields auto-accepted (coverage)")
    ax.set_ylabel("error rate among accepted (%)")
    ax.set_title(f"Risk vs coverage, {split} ({full['fields']} fields)")
    ax.grid(alpha=.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / f"risk_coverage_{split}.png", dpi=150)
    plt.close(fig)
    md += [f"![risk-coverage {split}](figures/risk_coverage_{split}.png)", ""]

    # silent errors that survive the gate: the honest failure list
    left = []
    for p in pages:
        for k, d in gate_page(raws[p["id"]], p).items():
            kind = p["fields"][k]["kind"]
            if d.status == ACCEPT and normalise(d.value, kind) != normalise(p["fields"][k]["value"], kind):
                left.append(f"| {p['id']} | {k} | `{p['fields'][k]['value']}` | `{d.value}` |")
    md += [f"**Silent errors left after the gate: {len(left)}**", ""]
    if left:
        md += ["| page | field | truth | accepted value |", "|---|---|---|---|", *left[:30], ""]

Path("docs/RESULTS.md").write_text("\n".join(md))
print("wrote docs/RESULTS.md and", ", ".join(str(p) for p in sorted(FIG.glob("*.png"))))
