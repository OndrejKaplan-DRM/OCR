"""Motor B: PP-OCRv5 (PaddleOCR) v ONNX Runtime – detektor oblastí textu (DB) a rozpoznávač řádku (SVTR + CTC).

Bez balíku Paddle i bez RapidOCR: předzpracování a dekódování CTC jsou tady (40 řádků), takže máme ke každému znaku
pravděpodobnost, varianty a polohu v řádku – to hlasování potřebuje. Modely: Apache-2.0 (packaging/get_models.py).

Ověřeno 2026-12-08: rozpoznávač chce **těsný výřez řádku** (okraj 0–3 px). S okrajem 30 px ztratil polovinu znaků."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import cv2
import numpy as np

REC_H = 48


@dataclass
class PChar:
    c: str
    p: float                       # pravděpodobnost znaku (maximum přes jeho úsek CTC)
    x0: float                      # poloha v bodech výřezu
    x1: float
    alts: list[tuple[str, float]] = field(default_factory=list)


@dataclass
class PRead:
    text: str
    chars: list[PChar]
    score: float                   # průměrná pravděpodobnost znaků


def _session(path: str, threads: int):
    import onnxruntime as ort
    ort.set_default_logger_severity(3)
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.inter_op_num_threads = 1
    so.log_severity_level = 3
    return ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])


def _dict(yml: str) -> list[str]:
    import yaml
    with open(yml, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    return ["<blank>"] + [str(c) for c in d["PostProcess"]["character_dict"]] + [" "]


class Recognizer:
    def __init__(self, model_dir: str, threads: int = 2):
        self.sess = _session(os.path.join(model_dir, "latin_rec.onnx"), threads)
        self.chars = _dict(os.path.join(model_dir, "latin_rec.yml"))
        self.inp = self.sess.get_inputs()[0].name

    def read(self, crops: list[np.ndarray], batch: int = 8, on_batch=None) -> list[PRead]:
        """Šedé výřezy řádků → přečtený text se znaky. Dávky podle šířky (méně vycpávky).
        on_batch(indexy, přečtené) se volá po každé dávce (průběh pro okno: modrý čtecí rámeček)."""
        order = sorted(range(len(crops)), key=lambda i: crops[i].shape[1] / max(1, crops[i].shape[0]))
        out: list[PRead | None] = [None] * len(crops)
        for s in range(0, len(order), batch):
            idx = order[s:s + batch]
            ims, scales = [], []
            for i in idx:
                g = crops[i]
                nw = max(8, int(round(g.shape[1] * REC_H / max(1, g.shape[0]))))
                r = cv2.resize(g, (nw, REC_H), interpolation=cv2.INTER_LINEAR if nw > g.shape[1] else cv2.INTER_AREA)
                ims.append(r)
                scales.append(g.shape[1] / nw)
            mw = max(im.shape[1] for im in ims)
            x = np.zeros((len(ims), 3, REC_H, mw), np.float32)          # vycpávka 0 = šedá po normalizaci (jako Paddle)
            for k, im in enumerate(ims):
                v = (im.astype(np.float32) / 255.0 - 0.5) / 0.5
                x[k, :, :, :im.shape[1]] = v[None]
            y = self.sess.run(None, {self.inp: x})[0]
            for k, i in enumerate(idx):
                steps = y.shape[1]
                px = mw / steps * scales[k]                       # bodů výřezu na krok CTC
                limit = int(np.ceil(ims[k].shape[1] / (mw / steps)))
                out[i] = self._decode(y[k, :limit], px)
            if on_batch is not None:
                on_batch(list(idx), [out[i] for i in idx])
        return out  # type: ignore[return-value]

    def _decode(self, prob: np.ndarray, px: float) -> PRead:
        idx = prob.argmax(1)
        chars: list[PChar] = []
        prev, start = 0, 0
        for t in range(len(idx) + 1):
            k = int(idx[t]) if t < len(idx) else -1
            if t < len(idx) and k == prev:
                continue
            if prev != 0 and t > start:                             # konec úseku znaku prev
                seg = prob[start:t, prev]
                peak = start + int(seg.argmax())
                top = np.argsort(prob[peak])[::-1][:4]
                alts = [(self.chars[j], float(prob[peak, j])) for j in top if j not in (0, prev) and prob[peak, j] > 0.02]
                chars.append(PChar(self.chars[prev], float(seg.max()), start * px, t * px, alts))
            prev, start = k, t
        text = "".join(c.c for c in chars)
        score = float(np.mean([c.p for c in chars])) if chars else 0.0
        return PRead(text, chars, score)


class Detector:
    """DB detektor: mapa pravděpodobnosti textu → obdélníky řádků (obraz je už narovnaný, stačí osově rovnoběžné)."""

    def __init__(self, model_dir: str, threads: int = 2, long_side: int = 2048):
        self.sess = _session(os.path.join(model_dir, "det_mobile.onnx"), threads)
        self.inp = self.sess.get_inputs()[0].name
        self.long_side = long_side

    def boxes(self, gray: np.ndarray, thresh: float = 0.3, box_thresh: float = 0.5, unclip: float = 1.6) -> list[tuple[int, int, int, int]]:
        h, w = gray.shape
        k = min(1.0, self.long_side / max(h, w))
        nh, nw = max(32, int(round(h * k / 32)) * 32), max(32, int(round(w * k / 32)) * 32)
        im = cv2.resize(gray, (nw, nh), interpolation=cv2.INTER_AREA)
        bgr = np.repeat(im[:, :, None], 3, 2).astype(np.float32) / 255.0
        bgr = (bgr - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
        y = self.sess.run(None, {self.inp: bgr.transpose(2, 0, 1)[None]})[0][0, 0]
        self.last_map = y                                       # mapa „kam padne zrak“ pro průběh v okně
        bitmap = (y > thresh).astype(np.uint8)
        cnts, _ = cv2.findContours(bitmap, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        sx, sy = w / nw, h / nh
        out = []
        for c in cnts:
            x, yy, bw, bh = cv2.boundingRect(c)
            if bw < 3 or bh < 3:
                continue
            mask = np.zeros((bh, bw), np.uint8)
            cv2.drawContours(mask, [c - [x, yy]], -1, 1, -1)
            score = float((y[yy:yy + bh, x:x + bw] * mask).sum() / max(1, mask.sum()))
            if score < box_thresh:
                continue
            area, peri = cv2.contourArea(c), cv2.arcLength(c, True)
            d = area * unclip / max(1.0, peri)                   # rozšíření jako v DB (unclip)
            x0, y0 = (x - d) * sx, (yy - d) * sy
            x1, y1 = (x + bw + d) * sx, (yy + bh + d) * sy
            out.append((max(0, int(x0)), max(0, int(y0)), min(w, int(np.ceil(x1))), min(h, int(np.ceil(y1)))))
        return out
