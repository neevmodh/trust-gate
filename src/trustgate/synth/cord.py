"""Public benchmark: CORD-v2 receipts (naver-clova-ix/cord-v2, CC-BY-4.0). Evaluation only.

    python -m trustgate.synth.cord --n 100

Writes data/generated/cord/ in the same manifest format as the synthetic splits.
A field missing from a receipt has value None: the right answer is to abstain.
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

FIELDS = {  # our key -> (CORD section, CORD key)
    "total_price": ("total", "total_price"),
    "subtotal_price": ("sub_total", "subtotal_price"),
    "tax_price": ("sub_total", "tax_price"),
    "cash_price": ("total", "cashprice"),
    "change_price": ("total", "changeprice"),
}
PARQUET = "data/test-00000-of-00001-9c204eb3f4e11791.parquet"


def build(out: Path, n: int = 100) -> Path:
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    from PIL import Image

    table = pq.read_table(hf_hub_download("naver-clova-ix/cord-v2", PARQUET, repo_type="dataset"))
    split_dir = out / "cord"
    (split_dir / "images").mkdir(parents=True, exist_ok=True)
    manifest = split_dir / "manifest.jsonl"
    rows = table.to_pylist()[:n]
    with manifest.open("w") as fh:
        for i, row in enumerate(rows):
            gt = json.loads(row["ground_truth"])["gt_parse"]
            fields = {}
            for key, (sec, ck) in FIELDS.items():
                val = (gt.get(sec) or {}).get(ck)
                if isinstance(val, list):  # rare multi-value; keep the first
                    val = val[0] if val else None
                fields[key] = {"value": val, "kind": "price"}
            pid = f"cord-{i:04d}"
            img = Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")
            path = split_dir / "images" / f"{pid}.png"
            img.save(path, optimize=True)
            fh.write(json.dumps({
                "id": pid, "base_id": pid, "doc_type": "cord_receipt",
                "image": str(path.relative_to(split_dir)), "degradation": "clean", "severity": 0,
                "attacks": [], "attack_values": {}, "injection_text": "", "page_text": "",
                "rules": ["cash_change"], "fields": fields,
                "source": "CORD-v2 test (CC-BY-4.0)",
            }) + "\n")
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/generated")
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    m = build(Path(a.out), a.n)
    print(f"wrote {sum(1 for _ in m.open())} receipts to {m}")


if __name__ == "__main__":
    main()
