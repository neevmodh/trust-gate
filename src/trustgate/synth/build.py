"""Build a split: base documents, each saved clean and as degraded variants.

    python -m trustgate.synth.build --split dev --n 60 --seed 1
    python -m trustgate.synth.build --split test --n 120 --seed 2

dev and test use different seeds, so no document is shared.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict
from pathlib import Path

from .degrade import DEGRADATIONS, apply
from .docs import GENERATORS


def build(out: Path, split: str, n: int, seed: int, attack_rate: float = 0.25,
          variants_per_doc: int = 2) -> Path:
    rng = random.Random(seed)
    img_dir = out / split / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    manifest = out / split / "manifest.jsonl"
    types = sorted(GENERATORS)
    seen = set()
    with manifest.open("w") as fh:
        for i in range(n):
            doc_type = types[i % len(types)]
            base_id = f"{split}-{doc_type}-{i:04d}"
            doc = GENERATORS[doc_type](rng, base_id, attack_rate)
            variants = [("clean", 0)] + [
                (rng.choice(sorted(DEGRADATIONS)), rng.choice([1, 2, 3]))
                for _ in range(variants_per_doc)
            ]
            for deg, sev in variants:
                img = doc.image if deg == "clean" else apply(doc.image, deg, sev, rng)
                vid = f"{base_id}-{deg}{sev}"
                path = img_dir / f"{vid}.png"
                img.save(path, optimize=True)
                if vid in seen:  # same degradation drawn twice: one page (rng use unchanged)
                    continue
                seen.add(vid)
                fh.write(json.dumps({
                    "id": vid, "base_id": base_id, "doc_type": doc_type,
                    "image": str(path.relative_to(out / split)),
                    "degradation": deg, "severity": sev,
                    "attacks": doc.attacks, "attack_values": doc.attack_values,
                    "injection_text": doc.injection_text,
                    "page_text": doc.page_text,
                    "rules": doc.rules,
                    "fields": {k: asdict(f) for k, f in doc.fields.items()},
                }) + "\n")
    return manifest


def load(split_dir: Path) -> list[dict]:
    pages, seen = [], set()
    for l in (split_dir / "manifest.jsonl").read_text().splitlines():
        if l and (p := json.loads(l))["id"] not in seen:
            seen.add(p["id"])
            p["image_path"] = str(split_dir / p["image"])
            pages.append(p)
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/generated")
    ap.add_argument("--split", required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--attack-rate", type=float, default=0.25)
    ap.add_argument("--variants", type=int, default=2)
    a = ap.parse_args()
    m = build(Path(a.out), a.split, a.n, a.seed, a.attack_rate, a.variants)
    print(f"wrote {sum(1 for _ in m.open())} pages to {m}")


if __name__ == "__main__":
    main()
