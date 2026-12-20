"""Deterministic format and checksum validators for Indian document fields.

Each validator returns True or False. Nothing here calls a model.
Generators at the bottom make checksum-valid FAKE values for synthetic data only.
"""

from __future__ import annotations

import re
from datetime import date

# ---------------------------------------------------------------- Verhoeff (Aadhaar)

_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]
_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_valid(digits: str) -> bool:
    """True if the digit string (check digit included) passes Verhoeff."""
    if not digits.isdigit():
        return False
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_check_digit(digits: str) -> str:
    """Check digit to append to `digits`."""
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def _strip(value: str) -> str:
    return re.sub(r"[\s\-]", "", value or "")


# ---------------------------------------------------------------- IDs


def aadhaar_valid(value: str) -> bool:
    """12 digits, first digit 2-9, Verhoeff check digit. Spaces and dashes are ignored."""
    v = _strip(value)
    return bool(re.fullmatch(r"[2-9]\d{11}", v)) and verhoeff_valid(v)


_PAN_ENTITY = set("PCHFATBLJG")


def pan_valid(value: str) -> bool:
    """AAAAA9999A with a valid holder-type letter in position 4. PAN has no public checksum."""
    v = _strip(value).upper()
    return bool(re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", v)) and v[3] in _PAN_ENTITY


_GST_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        prod = _GST_CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += prod // 36 + prod % 36
    return _GST_CHARS[(36 - total % 36) % 36]


def gstin_valid(value: str) -> bool:
    """15 chars: state code, embedded PAN, entity digit, Z, mod-36 check character."""
    v = _strip(value).upper()
    if not re.fullmatch(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]", v):
        return False
    if not (1 <= int(v[:2]) <= 38 or int(v[:2]) == 97 or int(v[:2]) == 99):
        return False
    return pan_valid(v[2:12]) and gstin_check_char(v[:14]) == v[14]


def gstin_embedded_pan(value: str) -> str | None:
    v = _strip(value).upper()
    return v[2:12] if len(v) == 15 else None


def ifsc_valid(value: str) -> bool:
    """4 letters, a literal zero, then 6 alphanumerics."""
    return bool(re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", _strip(value).upper()))


def pin_valid(value: str) -> bool:
    """6 digits, first digit 1-9."""
    return bool(re.fullmatch(r"[1-9]\d{5}", _strip(value)))


def mobile_valid(value: str) -> bool:
    """Indian mobile: optional +91 or 0 prefix, then 10 digits starting 6-9."""
    v = _strip(value)
    v = re.sub(r"^(\+?91|0)", "", v) if len(v) > 10 else v
    return bool(re.fullmatch(r"[6-9]\d{9}", v))


# ---------------------------------------------------------------- dates and money


def date_valid(value: str, *, min_year: int = 1900, max_year: int | None = None) -> bool:
    """dd/mm/yyyy, dd-mm-yyyy or dd.mm.yyyy that is a real calendar date."""
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", (value or "").strip())
    if not m:
        return False
    d, mo, y = (int(g) for g in m.groups())
    if y < min_year or y > (max_year or date.today().year + 1):
        return False
    try:
        date(y, mo, d)
    except ValueError:
        return False
    return True


def parse_amount(value: str) -> float | None:
    """'₹ 1,23,456.50' or 'Rs. 1234' -> 123456.5. None if not a plain amount."""
    v = re.sub(r"(?i)rs\.?|inr|₹|/-|\s", "", value or "").replace(",", "")
    return float(v) if re.fullmatch(r"\d+(\.\d{1,2})?", v) else None


def amounts_close(a: float, b: float, tol: float = 0.01) -> bool:
    return abs(a - b) <= tol


# ---------------------------------------------------------------- registry

FIELD_VALIDATORS = {
    "aadhaar": aadhaar_valid,
    "pan": pan_valid,
    "gstin": gstin_valid,
    "ifsc": ifsc_valid,
    "pin": pin_valid,
    "mobile": mobile_valid,
    "date": date_valid,
    "amount": lambda v: parse_amount(v) is not None,
    "price": lambda v: bool(re.fullmatch(r"(?i)(rp\.?\s*)?\d{1,3}([.,\s]?\d{3})*([.,]\d{1,2})?", (v or "").strip())),
    "int": lambda v: bool(re.fullmatch(r"\d+", (v or "").strip())),
}


def validate_field(kind: str, value: str) -> bool | None:
    """True/False if a validator exists for this field kind, None if it has none."""
    fn = FIELD_VALIDATORS.get(kind)
    return None if fn is None else bool(fn(value))


# ---------------------------------------------------------------- FAKE value generators

def make_fake_aadhaar(rng) -> str:
    body = str(rng.randint(2, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(10))
    return body + verhoeff_check_digit(body)


def make_fake_pan(rng, entity: str = "P") -> str:
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return (
        "".join(rng.choice(letters) for _ in range(3))
        + entity
        + rng.choice(letters)
        + "".join(str(rng.randint(0, 9)) for _ in range(4))
        + rng.choice(letters)
    )


def make_fake_gstin(rng, state_code: int = 27, pan: str | None = None) -> str:
    pan = pan or make_fake_pan(rng, entity="C")
    body = f"{state_code:02d}{pan}{rng.randint(1, 9)}Z"
    return body + gstin_check_char(body)


def make_fake_ifsc(rng) -> str:
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return "".join(rng.choice(letters) for _ in range(4)) + "0" + "".join(
        rng.choice(letters + "0123456789") for _ in range(6)
    )
