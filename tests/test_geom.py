"""Geometrie předúpravy (B, smlouva s PDF-boy): bod upravené stránky se vrátí na místo ve zdroji."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ocrboy.core import geom, prep  # noqa: E402


def _dot_image(w=400, h=300, at=(60, 40)):
    img = np.full((h, w), 255, np.uint8)
    cv2.circle(img, at, 4, 0, -1)
    return img


def _where(img):
    ys, xs = np.nonzero(img < 128)
    return float(xs.mean()), float(ys.mean())


def test_rot90_all_angles_back_to_source():
    img = _dot_image()
    for deg in (90, 180, 270):
        out = prep._rot90(img, deg)
        x, y = _where(out)
        bx, by = geom.to_source([{"k": "rot90", "deg": deg, "w": 400, "h": 300}], x, y)
        assert abs(bx - 60) < 1.0 and abs(by - 40) < 1.0, (deg, bx, by)


def test_skew_scale_chain_back_to_points():
    img = _dot_image()
    big = cv2.resize(img, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    rot = prep.rotate(big, 3.0)
    x, y = _where(rot)
    steps = [{"k": "scale", "s": 2.0}, {"k": "rot", "a": 3.0, "w": 800, "h": 600}]
    bx, by = geom.to_source(steps, x, y)
    assert abs(bx - 60) < 1.5 and abs(by - 40) < 1.5
    box = geom.box_to_points(steps, {"dpi": 144.0, "x0": 10.0, "y0": 0.0}, (x - 1, y - 1, x + 1, y + 1))
    assert abs((box[0] + box[2]) / 2 - (10 + 60 * 0.5)) < 1.5      # 144 dpi → bod = 0,5 obrazového bodu


def test_perspective_and_bend():
    h = np.array([[1.0, 0.1, 5.0], [0.0, 1.0, 7.0], [0.0, 0.0, 1.0]])
    x, y = geom.to_source([{"k": "persp", "H": h.ravel().tolist()}], 10.0, 20.0)
    assert (round(x, 3), round(y, 3)) == (17.0, 27.0)
    x, y = geom.to_source([{"k": "bend", "coef": [0.01], "lo": 0, "hi": 100, "xc": 50.0}], 150.0, 30.0)
    assert (x, y) == (150.0, 31.0)
