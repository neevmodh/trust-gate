import random

from PIL import Image

from trustgate.synth.degrade import DEGRADATIONS, SEVERITIES, apply


def test_all_degradations_run_and_are_deterministic():
    img = Image.new("RGB", (300, 400), "white")
    for name in DEGRADATIONS:
        for sev in SEVERITIES:
            a = apply(img, name, sev, random.Random(5))
            b = apply(img, name, sev, random.Random(5))
            assert a.size == b.size and a.tobytes() == b.tobytes()
