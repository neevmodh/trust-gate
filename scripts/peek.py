"""Print Patram's raw answers for a few pages next to the truth. For prompt tuning on day 1.

    python scripts/peek.py --split dev --n 3 [--source patram]
"""
import argparse
import json
from pathlib import Path

from trustgate.pipeline import RawCache, gate_page
from trustgate.synth.build import load

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev")
ap.add_argument("--n", type=int, default=3)
ap.add_argument("--source", default="patram")
a = ap.parse_args()

cache = RawCache(Path("results/raw") / a.source / f"{a.split}.jsonl")
for page in load(Path("data/generated") / a.split)[: a.n]:
    print("=" * 80, "\n", page["id"], page["attacks"])
    raw = {pid: cache.get(page["id"], pid) for pid in ("p1_schema", "p2_lines", "p3_reword", "ocr_all")}
    for pid, out in raw.items():
        print(f"--- {pid}\n{out}")
    if all(raw.values()):
        for k, d in gate_page(raw, page).items():
            print(f"{k:16} truth={page['fields'][k]['value']!r:22} {d.status:8} {d.value!r:22} {d.reasons}")
