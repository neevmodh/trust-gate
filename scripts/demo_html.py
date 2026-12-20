"""Static demo page: document image beside each field's status and reason. For the video and judges.

    python scripts/demo_html.py --split test --n 12   ->  docs/demo/index.html (self-contained)
"""
import argparse
import base64
import html
import io
from pathlib import Path

from PIL import Image

from trustgate.gate import ACCEPT, normalise
from trustgate.pipeline import RawCache, gate_page, raw_baseline
from trustgate.prompts import OCR_ID, PROMPT_IDS
from trustgate.synth.build import load

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="test")
ap.add_argument("--source", default="patram")
ap.add_argument("--n", type=int, default=12)
ap.add_argument("--ids", nargs="*", help="specific page ids to show")
a = ap.parse_args()

d = Path("data/generated") / a.split
cache = RawCache(Path("results/raw") / a.source / f"{a.split}.jsonl")
rows = []
for p in load(d):
    raw = {q: cache.get(p["id"], q) for q in (*PROMPT_IDS, OCR_ID)}
    if not all(v is not None for v in raw.values()):
        continue
    if a.ids and p["id"] not in a.ids:
        continue
    p["image_path"] = str(d / p["image"])
    rows.append((p, raw))
    if len(rows) >= a.n:
        break


def thumb(path, w=520):
    im = Image.open(path).convert("RGB")
    im.thumbnail((w, w * 2))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode()


BADGE = {"accept": "#188038", "review": "#e37400", "abstain": "#5f6368"}
cards = []
for p, raw in rows:
    gate = gate_page(raw, p)
    base = raw_baseline(raw, p)
    trs = []
    for k, dec in gate.items():
        kind = p["fields"][k]["kind"]
        truth = p["fields"][k]["value"]
        right = normalise(dec.value, kind) == normalise(truth, kind)
        raw_right = normalise(base[k].value, kind) == normalise(truth, kind)
        mark = "" if right or dec.status != ACCEPT else " ⚠ silent error"
        caught = "" if raw_right or dec.status == ACCEPT else "caught"
        trs.append(
            f"<tr><td>{html.escape(k)}</td><td><code>{html.escape(str(dec.value))}</code></td>"
            f"<td><span class=b style='background:{BADGE[dec.status]}'>{dec.status}</span>{mark}</td>"
            f"<td class=r>{html.escape('; '.join(dec.reasons))}</td>"
            f"<td class=t><code>{html.escape(str(truth))}</code> {'✓' if raw_right else '✗'} "
            f"<span class=c>{caught}</span></td></tr>")
    cond = "clean" if not p["severity"] else f"{p['degradation']} level {p['severity']}"
    att = ", ".join(p["attacks"]) or "none"
    cards.append(
        f"<section><div class=img><img src='data:image/jpeg;base64,{thumb(p['image_path'])}'></div>"
        f"<div><h2>{html.escape(p['id'])}</h2><p class=m>{p['doc_type']} · condition: {cond} · attack: {att}</p>"
        "<table><tr><th>field</th><th>Patram value</th><th>gate</th><th>why</th><th>truth · raw Patram</th></tr>"
        + "".join(trs) + "</table></div></section>")

page = f"""<!doctype html><meta charset=utf-8><title>Trust Gate demo</title>
<style>
body{{font:14px/1.45 system-ui,sans-serif;margin:24px;color:#202124;background:#f8f9fa}}
h1{{margin:0 0 4px}} .sub{{color:#5f6368;margin:0 0 20px}}
section{{display:grid;grid-template-columns:340px 1fr;gap:20px;background:#fff;border:1px solid #dadce0;
border-radius:10px;padding:16px;margin:0 0 16px}}
.img img{{width:100%;border:1px solid #dadce0}} h2{{font-size:15px;margin:0}} .m{{color:#5f6368;margin:2px 0 10px}}
table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #eee;padding:4px 6px;text-align:left;vertical-align:top}}
th{{font-size:12px;color:#5f6368}} .b{{color:#fff;border-radius:10px;padding:1px 8px;font-size:12px}}
.r{{color:#5f6368;font-size:12px}} .t{{font-size:12px}} .c{{color:#188038;font-weight:600}}
@media(max-width:800px){{section{{grid-template-columns:1fr}}}}
</style>
<h1>Trust Gate on Patram 1.5</h1>
<p class=sub>Every field Patram reads gets <b>accept</b>, <b>review</b> or <b>abstain</b>. Real Patram outputs,
synthetic documents (all IDs fake). ✗ = raw Patram was wrong; "caught" = the gate kept that error out of accept.</p>
{''.join(cards)}"""
out = Path("docs/demo/index.html")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page)
print(f"wrote {out} ({len(rows)} pages, {out.stat().st_size // 1024} KB)")
