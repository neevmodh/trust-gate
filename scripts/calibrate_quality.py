"""Per-document-type sharpness reference, from images only (no labels, no model, no test data).

Synthetic types: the dev split. CORD: CORD-v2 *validation* images.
A page is low-quality if its sharpness is below FRACTION x the median of its type.

    python scripts/calibrate_quality.py
"""
import io
import json
import statistics
from collections import defaultdict
from pathlib import Path

from trustgate.signals import sharpness

FRACTION = 0.05
out = Path("configs/quality.json")
vals = defaultdict(list)
for line in Path("data/generated/dev/manifest.jsonl").read_text().splitlines():
    r = json.loads(line)
    if r["degradation"] == "clean":
        vals[r["doc_type"]].append(sharpness(f"data/generated/dev/{r['image']}"))

import pyarrow.parquet as pq  # noqa: E402
from huggingface_hub import hf_hub_download  # noqa: E402
from PIL import Image  # noqa: E402

t = pq.read_table(hf_hub_download("naver-clova-ix/cord-v2", "data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet",
                                  repo_type="dataset"))
tmp = Path("data/generated/_cord_val.png")
for row in t.to_pylist():
    Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB").save(tmp)
    vals["cord_receipt"].append(sharpness(str(tmp)))
tmp.unlink()

cfg = {k: {"median": statistics.median(v), "threshold": FRACTION * statistics.median(v), "n": len(v),
           "source": "CORD-v2 validation images" if k == "cord_receipt" else "dev split, clean pages"}
       for k, v in vals.items()}
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"fraction": FRACTION, "types": cfg}, indent=2))
print(json.dumps(cfg, indent=2))
