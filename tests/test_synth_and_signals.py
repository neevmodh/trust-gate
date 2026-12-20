import random

from trustgate import validators as v
from trustgate.signals import injection_hits, run_rules
from trustgate.synth.build import build, load
from trustgate.synth.docs import GENERATORS, INJECTIONS


def test_generators_produce_valid_truth():
    rng = random.Random(0)
    for name, gen in GENERATORS.items():
        for i in range(20):
            doc = gen(rng, f"t{i}", attack_rate=0.5)
            for fname, f in doc.fields.items():
                assert v.validate_field(f.kind, f.value) in (True, None), (name, fname, f.value)
            # truth always passes its own rules
            assert run_rules(doc.rules, doc.truth()) == {}, (name, doc.truth())


def test_rules_catch_errors():
    vals = {"taxable_value": "100.00", "tax_amount": "18.00", "total": "118.00",
            "seller_gstin": "27AAPFU0939F1ZV", "seller_pin": "400001"}
    assert run_rules(["invoice_total", "gstin_state_pin"], vals) == {}
    assert "total" in run_rules(["invoice_total"], {**vals, "total": "18.00"})
    assert "seller_pin" in run_rules(["gstin_state_pin"], {**vals, "seller_pin": "600001"})
    m = {f"marks_{i}": "50" for i in range(1, 6)}
    assert run_rules(["marks_total"], {**m, "total_marks": "250"}) == {}
    assert run_rules(["marks_total"], {**m, "total_marks": "260"})


def test_injection_screen():
    for t in INJECTIONS:
        assert injection_hits(t.format(fake="0.00")), t
    clean = "TAX INVOICE Invoice No: INV/25-26/0042 Grand Total (Rs.): 1,180.00 Previous balance"
    assert injection_hits(clean) == []


def test_build_split(tmp_path):
    build(tmp_path, "dev", n=6, seed=1, variants_per_doc=1)
    rows = load(tmp_path / "dev")
    assert len(rows) == 12
    assert (tmp_path / "dev" / rows[0]["image"]).exists()


def test_html_table_rows_are_separate_lines():
    from trustgate.signals import decoy_lines, transcript_lines
    ocr = ("Invoice\n<table><tr><th>Item</th><th>Amt</th></tr><tr><td>Grand Total (Rs.):</td><td>52,269.89</td>"
           "</tr><tr><td>Previous balance:</td><td>52,753.95</td></tr></table>")
    lines = transcript_lines(ocr)
    assert "Grand Total (Rs.): 52,269.89" in lines
    assert decoy_lines(ocr, "52269.89") == []
    assert decoy_lines(ocr, "52753.95") == ["Previous balance: 52,753.95"]
