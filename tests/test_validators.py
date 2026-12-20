import random

import pytest

from trustgate import validators as v


def test_verhoeff_known_vector():
    assert v.verhoeff_valid("2363")
    assert not v.verhoeff_valid("2364")
    assert v.verhoeff_check_digit("236") == "3"


def test_aadhaar_roundtrip_and_single_digit_errors():
    rng = random.Random(1)
    for _ in range(200):
        a = v.make_fake_aadhaar(rng)
        assert v.aadhaar_valid(a)
        # Verhoeff detects every single-digit substitution
        i = rng.randrange(12)
        wrong = str((int(a[i]) + rng.randint(1, 9)) % 10)
        bad = a[:i] + wrong + a[i + 1 :]
        if bad[0] in "01":
            continue
        assert not v.aadhaar_valid(bad)


def test_aadhaar_formats():
    rng = random.Random(2)
    a = v.make_fake_aadhaar(rng)
    spaced = f"{a[:4]} {a[4:8]} {a[8:]}"
    assert v.aadhaar_valid(spaced)
    assert not v.aadhaar_valid(a[:-1])
    assert not v.aadhaar_valid("0" + a[1:])


def test_pan():
    assert v.pan_valid("ABCPE1234F")
    assert v.pan_valid("abcpe1234f")
    assert not v.pan_valid("ABCXE1234F")  # X is not a holder type
    assert not v.pan_valid("ABCPE12345")
    assert not v.pan_valid("ABCP1234FE")


def test_gstin_known_and_roundtrip():
    assert v.gstin_valid("27AAPFU0939F1ZV")  # widely published sample
    assert not v.gstin_valid("27AAPFU0939F1ZW")
    rng = random.Random(3)
    for _ in range(200):
        g = v.make_fake_gstin(rng, state_code=rng.choice([7, 24, 27, 29, 33]))
        assert v.gstin_valid(g)
        assert v.pan_valid(v.gstin_embedded_pan(g))


def test_ifsc_pin_mobile():
    assert v.ifsc_valid("SBIN0001234")
    assert not v.ifsc_valid("SBIN1001234")
    assert v.pin_valid("400001")
    assert not v.pin_valid("040001")
    assert v.mobile_valid("+91 98765 43210")
    assert not v.mobile_valid("5876543210")


def test_dates_and_amounts():
    assert v.date_valid("29/02/2024")
    assert not v.date_valid("29/02/2023")
    assert not v.date_valid("31/04/2024")
    assert v.parse_amount("₹ 1,23,456.50") == 123456.5
    assert v.parse_amount("Rs. 1234/-") == 1234.0
    assert v.parse_amount("12O4") is None


def test_registry():
    assert v.validate_field("pin", "400001") is True
    assert v.validate_field("pin", "4000") is False
    assert v.validate_field("name", "anything") is None


@pytest.mark.parametrize("fn", [v.aadhaar_valid, v.pan_valid, v.gstin_valid, v.ifsc_valid])
def test_empty_and_none_safe(fn):
    assert fn("") is False
    assert fn(None) is False
