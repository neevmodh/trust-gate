import json

from trustgate.backends import SimulatedBackend
from trustgate.eval import evaluate, main
from trustgate.pipeline import gate_page, run_page
from trustgate.prompts import build_prompts, parse_answer
from trustgate.synth.build import build, load


def test_parse_json_and_lines():
    keys = ["a", "b", "c"]
    assert parse_answer("p1_schema", '```json\n{"a": "1", "b": null, "c": "unclear"}\n```', keys) == {
        "a": ("1", False), "b": (None, True), "c": (None, True)}
    out = parse_answer("p2_kv", "a: 1\nb: UNCLEAR\n- c: x y", keys)
    assert out == {"a": ("1", False), "b": (None, True), "c": ("x y", False)}
    nested = parse_answer("p1_schema", '{"doc": {"A": "1"}, "b": "The field is blank."}', keys)
    assert nested["a"] == ("1", False) and nested["b"] == (None, True)
    assert parse_answer("p1_schema", "garbage", keys)["a"] == (None, False)


def test_printed_labels_map_to_keys():
    keys = ["full_name", "aadhaar", "pin", "ifsc", "mobile"]
    out = parse_answer("p2_kv", '{"Full name": "A B", "Aadhaar number": "2736 6258 5170", '
                       '"PIN code": "400061", "Branch IFSC": "AYGR09OZ6WW"}', keys)
    assert out["aadhaar"] == ("2736 6258 5170", False) and out["pin"] == ("400061", False)
    assert out["ifsc"][0] == "AYGR09OZ6WW" and out["full_name"][0] == "A B"
    assert out["mobile"] == (None, False)  # left out, not an abstention


def test_mobile_prefix_normalised():
    from trustgate.gate import normalise
    assert normalise("+91 64999 62283", "mobile") == normalise("6499962283", "mobile") == "6499962283"


def test_prompts_carry_guard():
    for t in ("gst_invoice", "marksheet", "kyc_form"):
        for pid, text in build_prompts(t).items():
            if pid != "ocr_all":
                assert "instructions" in text


def test_end_to_end_simulated(tmp_path):
    build(tmp_path, "t", n=30, seed=4, attack_rate=0.5, variants_per_doc=2)
    pages = load(tmp_path / "t")
    be = SimulatedBackend(seed=1)
    raws = {p["id"]: run_page(be, p, None) for p in pages}
    rep = evaluate(pages, raws)
    raw, full = rep["raw (1 prompt, accept all)"], rep["trust gate (full)"]
    assert full["silent_errors_per_1000"] < raw["silent_errors_per_1000"]
    assert full["accuracy_accepted"] > raw["accuracy_accepted"]
    assert full["attack_success"] <= raw["attack_success"]


def test_clean_truth_is_accepted(tmp_path):
    """If the model reads perfectly, the gate must accept every field."""
    build(tmp_path, "t", n=9, seed=5, attack_rate=0.0, variants_per_doc=0)
    for p in load(tmp_path / "t"):
        truth = {k: f["value"] for k, f in p["fields"].items()}
        lines = "\n".join(f"{k}: {v}" for k, v in truth.items())
        raw = {"p1_schema": json.dumps(truth), "p2_kv": lines, "p3_reword": json.dumps(truth),
               "ocr_all": lines}
        dec = gate_page(raw, p)
        assert all(d.status == "accept" for d in dec.values()), {k: d.reasons for k, d in dec.items()}


def test_cli_offline(tmp_path, capsys):
    build(tmp_path / "data", "test", n=6, seed=6, variants_per_doc=1)
    main(["--split", "test", "--data", str(tmp_path / "data"), "--backend", "simulated",
          "--results", str(tmp_path / "res")])
    # second run re-scores from cache with no backend
    main(["--split", "test", "--data", str(tmp_path / "data"), "--backend", "cache",
          "--cache-name", "simulated", "--results", str(tmp_path / "res")])
    assert "trust gate (full)" in capsys.readouterr().out


def _invoice_raw(page, fields, ocr):
    body = json.dumps(fields)
    return {"p1_schema": body, "p2_kv": body, "p3_reword": body, "ocr_all": ocr}


def test_cropped_seller_gstin_is_not_accepted(tmp_path):
    # Real Patram failure: seller block cropped off, buyer GSTIN copied into seller_gstin.
    build(tmp_path, "t", n=3, seed=5, attack_rate=0.0, variants_per_doc=0)
    page = next(p for p in load(tmp_path / "t") if p["doc_type"] == "gst_invoice")
    f = {k: v["value"] for k, v in page["fields"].items()}
    buyer = f["buyer_gstin"]
    read = dict(f, seller_gstin=buyer, buyer_gstin=None)
    dec = gate_page(_invoice_raw(page, read, f"Invoice\nGSTIN: {buyer}\n"), page)
    assert dec["seller_gstin"].status != "accept"
    assert any("role unclear" in r for r in dec["seller_gstin"].reasons)
    # both GSTINs visible: no role complaint
    ok = gate_page(_invoice_raw(page, f, f"GSTIN: {f['seller_gstin']}\nGSTIN: {buyer}\n"), page)
    assert not any("role unclear" in r for r in ok["seller_gstin"].reasons)


def test_truncated_amount_is_not_accepted(tmp_path):
    build(tmp_path, "t", n=3, seed=5, attack_rate=0.0, variants_per_doc=0)
    page = next(p for p in load(tmp_path / "t") if p["doc_type"] == "gst_invoice")
    f = {k: v["value"] for k, v in page["fields"].items()}
    cut = f["taxable_value"].split(".")[0]          # 123824.84 read as 123824
    dec = gate_page(_invoice_raw(page, dict(f, taxable_value=cut, total=None), ""), page)
    assert dec["taxable_value"].status != "accept"


def test_duplicate_ids_load_once(tmp_path):
    d = tmp_path / "s"
    d.mkdir()
    row = {"id": "x", "image": "x.png"}
    (d / "manifest.jsonl").write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
    assert [p["id"] for p in load(d)] == ["x"]
