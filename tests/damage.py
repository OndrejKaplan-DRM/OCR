"""Poškození zkušebních stránek: napodobí, co se se skutečným dokumentem stane při skenování a focení.

Každé poškození je funkce (obraz RGB 300 DPI, rng) → (obraz, přípona, info). Info popisuje, co se stalo (úhel, DPI),
aby šlo měřit i předúpravu (natočení se má vrátit)."""
from __future__ import annotations

import io
import math
import random

import cv2
import numpy as np
from PIL import Image, ImageFilter


def _arr(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("RGB")).copy()


def _img(a: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _jpeg(img: Image.Image, q: int) -> Image.Image:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def _scale(img: Image.Image, dpi: int) -> Image.Image:
    f = dpi / 300
    return img.resize((round(img.width * f), round(img.height * f)), Image.Resampling.LANCZOS)


def _noise(a: np.ndarray, rng: random.Random, sigma: float) -> np.ndarray:
    g = np.random.default_rng(rng.randint(0, 2**31))
    return a.astype(np.float32) + g.normal(0, sigma, a.shape[:2])[..., None]


def clean(img, rng):
    a = _noise(_arr(img), rng, 2.0)
    return _img(a), ".png", {"dpi": 300, "angle": 0}


def jpeg150(img, rng):
    im = _scale(img, 150).filter(ImageFilter.GaussianBlur(0.4))
    return _jpeg(im, 55), ".jpg", {"dpi": 150, "angle": 0}


def _rotate(img: Image.Image, deg: float) -> Image.Image:
    return img.rotate(deg, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=(255, 255, 255))


def skew2(img, rng):
    deg = rng.choice([-1, 1]) * rng.uniform(1.5, 2.5)
    a = _noise(_arr(_rotate(img, deg)), rng, 3)
    return _img(a), ".png", {"dpi": 300, "angle": deg}


def skew7(img, rng):
    deg = rng.choice([-1, 1]) * rng.uniform(6, 8)
    im = _scale(_rotate(img, deg), 200)
    return _img(_noise(_arr(im), rng, 3)), ".png", {"dpi": 200, "angle": deg}


def rot90(img, rng):
    k = rng.choice([90, 270, 180])
    im = img.rotate(k, expand=True)
    return _scale(im, 200), ".png", {"dpi": 200, "angle": k}


def photo(img, rng):
    """List na stole: perspektiva, stín, rozmazání, JPEG; stůl kolem, list občas přesahuje záběr."""
    page = _arr(_scale(img, 160))
    h, w = page.shape[:2]
    cw, ch = int(w * 1.35), int(h * 1.25)
    g = np.random.default_rng(rng.randint(0, 2**31))
    base = np.array(rng.choice([(120, 90, 60), (90, 90, 95), (150, 130, 105)]), np.float32)
    canvas = base + g.normal(0, 9, (ch, cw, 1)).astype(np.float32)
    canvas = cv2.GaussianBlur(canvas, (0, 0), 3)
    j = lambda s: rng.uniform(-s, s)  # noqa: E731
    over = rng.random() < 0.35                       # list přes horní okraj záběru
    ox, oy = (cw - w) / 2, (ch - h) / 2 - (h * 0.08 if over else 0)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[ox + j(70), oy + j(60)], [ox + w + j(70), oy + j(60)],
                      [ox + w + j(90), oy + h + j(50)], [ox + j(90), oy + h + j(50)]])
    m = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(page.astype(np.float32), m, (cw, ch), borderValue=(0, 0, 0))
    mask = cv2.warpPerspective(np.ones((h, w), np.float32), m, (cw, ch))[..., None]
    a = canvas * (1 - mask) + warped * mask
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    ang = rng.uniform(0, 2 * math.pi)
    shade = 0.78 + 0.22 * ((np.cos(ang) * xx / cw + np.sin(ang) * yy / ch) % 1.0)
    a = a * shade[..., None] * np.array([1.0, 0.98, 0.93], np.float32)
    a = cv2.GaussianBlur(a, (0, 0), 0.9)
    im = _img(_noise(a, rng, 4))
    return _jpeg(im, 70), ".jpg", {"dpi": 160, "angle": 0, "over_edge": over}


def faded(img, rng):
    a = _arr(img).astype(np.float32)
    ink = 255 - a
    a = 255 - ink * rng.uniform(0.38, 0.5)
    a = a * np.array([1.0, 0.97, 0.86], np.float32)
    a = cv2.dilate(a, np.ones((2, 2), np.uint8))       # tenčí tahy (světlo se rozšíří do písma)
    im = _scale(_img(_noise(a, rng, 5)), 200)
    return im, ".png", {"dpi": 200, "angle": 0}


def copycopy(img, rng):
    g = cv2.cvtColor(_arr(_scale(img, 200)), cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.8)
    g = _noise(g[..., None].repeat(3, 2), rng, 18)[..., 0]
    b = np.where(g < rng.uniform(150, 175), 0, 255).astype(np.uint8)
    rs = np.random.default_rng(rng.randint(0, 2**31))
    speck = rs.random(b.shape) < 0.0015
    b[speck] = 0
    return Image.fromarray(b).convert("RGB"), ".png", {"dpi": 200, "angle": 0}


def dpi100(img, rng):
    im = _scale(img, 100).convert("L").convert("RGB")
    return _img(_noise(_arr(im), rng, 3)), ".png", {"dpi": 100, "angle": 0}


def wave(img, rng):
    a = _arr(_scale(img, 200)).astype(np.float32)
    h, w = a.shape[:2]
    amp, per = rng.uniform(6, 10), rng.uniform(1300, 1900)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    my = yy + amp * np.sin(2 * math.pi * xx / per)
    out = cv2.remap(a, xx, my, cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    return _img(_noise(out, rng, 3)), ".png", {"dpi": 200, "angle": 0, "wave": amp}


DAMAGES = {"cisty": clean, "jpeg150": jpeg150, "sklon2": skew2, "sklon7": skew7, "otoceno": rot90, "foto": photo,
           "vybledle": faded, "kopie": copycopy, "dpi100": dpi100, "zvlneni": wave}


def apply(img: Image.Image, name: str, rng: random.Random):
    return DAMAGES[name](img, rng)
