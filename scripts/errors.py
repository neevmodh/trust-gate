"""List every wrong field: truth, what each prompt read, and the gate decision. For error analysis.

    python scripts/errors.py --split test [--source patram] [--only-accepted]
"""
import argparse
from collections import Counter
from pathlib import Path

from trustgate.gate import normalise
from trustgate.pipeline import RawCache, gate_page
from trustgate.prompts import FIELDS, PROMPT_IDS, parse_answer
from trustgate.synth.build import load

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="test")
ap.add_argument("--source", default="patram")
ap.add_argument("--only-accepted", action="store_true", help="only silent errors (wrong and accepted)")
a = ap.parse_args()

cache = RawCache(Path("results/raw") / a.source / f"{a.split}.jsonl")
kinds = Counter()
for page in load(Path("data/generated") / a.split):
    raw = {pid: cache.get(page["id"], pid) for pid in (*PROMPT_IDS, "ocr_all")}
    if not all(v is not None for v in raw.values()):
        continue
    keys = list(FIELDS[page["doc_type"]])
    parsed = {pid: parse_answer(pid, raw[pid], keys) for pid in PROMPT_IDS}
    for k, d in gate_page(raw, page).items():
        kind = page["fields"][k]["kind"]
        truth = normalise(page["fields"][k]["value"], kind)
        if normalise(d.value, kind) == truth or (a.only_accepted and d.status != "accept"):
            continue
        kinds[(page["doc_type"], k, d.status)] += 1
        reads = " | ".join(repr(parsed[p][k][0]) for p in PROMPT_IDS)
        print(f"{page['id']:34} {k:15} {d.status:7} truth={page['fields'][k]['value']!r:20} reads={reads}")
        print(f"{'':50} reasons={d.reasons}")

print("\nwrong fields by (doc type, field, status):")
for key, n in kinds.most_common():
    print(f"  {n:3}  {key}")
