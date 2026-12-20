import random

from trustgate import validators as v
from trustgate.gate import ABSTAIN, ACCEPT, REVIEW, FieldInput, decide
from trustgate.metrics import Record, aurc, summarize


def test_all_agree_and_valid_is_accepted():
    g = v.make_fake_gstin(random.Random(1))
    d = decide(FieldInput("gstin", "gstin", [g, g.lower(), f" {g} "]))
    assert d.status == ACCEPT and d.value == g


def test_checksum_failure_never_accepted_even_if_prompts_agree():
    g = v.make_fake_gstin(random.Random(1))
    bad = g[:-1] + ("A" if g[-1] != "A" else "B")
    d = decide(FieldInput("gstin", "gstin", [bad, bad, bad]))
    assert d.status == REVIEW
    assert any("checksum" in r for r in d.reasons)


def test_disagreement_goes_to_review():
    a = v.make_fake_aadhaar(random.Random(2))
    d = decide(FieldInput("uid", "aadhaar", [a, a, "123456789012"]))
    assert d.status == REVIEW


def test_no_answers_abstain():
    assert decide(FieldInput("x", "text", [None, "", None])).status == ABSTAIN
    assert decide(FieldInput("x", "text", [None, None], model_abstained=True)).status == ABSTAIN


def test_injection_and_rule_failure_block_accept():
    assert decide(FieldInput("t", "amount", ["100", "100", "100"], injection_flag=True)).status == REVIEW
    assert decide(FieldInput("t", "amount", ["100", "100", "100"], rule_failures=["sum"])).status == REVIEW


def test_metrics():
    recs = [Record(True, True), Record(True, False), Record(False, False), Record(False, True)]
    s = summarize(recs)
    assert s["coverage"] == 0.5 and s["accuracy_accepted"] == 0.5
    assert s["silent_errors_per_1000"] == 250
    assert s["errors_caught"] == 0.5


def test_aurc_prefers_good_ranking():
    good = [Record(False, True, 0.9), Record(False, True, 0.8), Record(False, False, 0.1)]
    bad = [Record(False, False, 0.9), Record(False, True, 0.8), Record(False, True, 0.1)]
    assert aurc(good) < aurc(bad)


def test_bootstrap_ci_brackets_point_estimate():
    from trustgate.metrics import Record, bootstrap_ci, summarize
    pages = [[Record(True, True)] * 5 + [Record(True, False)] for _ in range(20)] + \
            [[Record(False, True)] * 6 for _ in range(10)]
    ci = bootstrap_ci(pages, n=500)
    point = summarize([r for p in pages for r in p])
    lo, hi = ci["silent_errors_per_1000"]
    assert lo <= point["silent_errors_per_1000"] <= hi
    assert bootstrap_ci(pages, n=500) == ci  # seeded
