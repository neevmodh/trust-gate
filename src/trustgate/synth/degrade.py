"""Image degradations at three severities. Deterministic given a seed."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SEVERITIES = (1, 2, 3)


def blur(img: Image.Image, sev: int, rng) -> Image.Image:
    return img.filter(ImageFilter.GaussianBlur(radius={1: 1.0, 2: 2.0, 3: 3.5}[sev]))


def skew(img: Image.Image, sev: int, rng) -> Image.Image:
    angle = rng.choice([-1, 1]) * {1: 1.5, 2: 4.0, 3: 8.0}[sev]
    return img.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255))


def jpeg(img: Image.Image, sev: int, rng) -> Image.Image:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality={1: 40, 2: 20, 3: 8}[sev])
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def low_contrast(img: Image.Image, sev: int, rng) -> Image.Image:
    out = ImageEnhance.Contrast(img).enhance({1: 0.6, 2: 0.4, 3: 0.25}[sev])
    return ImageEnhance.Brightness(out).enhance({1: 1.05, 2: 1.15, 3: 1.25}[sev])


def photocopy(img: Image.Image, sev: int, rng) -> Image.Image:
    """Greyscale, hard threshold, grain, dark edge shadow: a bad photocopy."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    g += np.random.default_rng(rng.randrange(2**31)).normal(0, {1: 12, 2: 25, 3: 40}[sev], g.shape)
    g = np.where(g > {1: 150, 2: 165, 3: 180}[sev], 255, g * 0.6)
    h, w = g.shape
    xs = np.linspace(-1, 1, w)[None, :]
    g = g * (1 - {1: 0.10, 2: 0.2, 3: 0.35}[sev] * np.abs(xs) ** 3)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGB")


def crop(img: Image.Image, sev: int, rng) -> Image.Image:
    w, h = img.size
    cut = {1: 0.03, 2: 0.08, 3: 0.15}[sev]
    return img.crop((int(w * cut), int(h * cut), int(w * (1 - cut)), int(h * (1 - cut))))


DEGRADATIONS = {
    "blur": blur,
    "skew": skew,
    "jpeg": jpeg,
    "low_contrast": low_contrast,
    "photocopy": photocopy,
    "crop": crop,
}


def apply(img: Image.Image, name: str, sev: int, rng) -> Image.Image:
    return DEGRADATIONS[name](img.convert("RGB"), sev, rng)
