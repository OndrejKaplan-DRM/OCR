"""Vstupy → stránky jako obraz RGB s odhadem DPI. PDF, JPG, PNG, TIFF (víc stran), BMP, WEBP.

- Obrázky se čtou přes Pillow (diakritika v cestě ve Windows; `cv2.imread` ji neunese) a otáčí se podle EXIF.
- PDF: stránka tvořená jedním obrázkem (sken, fotka) se vezme v původním rozlišení **i s maticí umístění** (fotka vložená
  pootočená o 90° nebo 93°; vykreslením by se ořízla a přibyly by bílé klíny, lekce PDF-boy D-040); jinak vykreslení 300 DPI.
  Obrázek z PDF se dekóduje přes `pymupdf.Pixmap` (bez EXIF – matice umístění počítá s pixely, jak jsou v PDF)."""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageOps

from . import textlayer

Image.MAX_IMAGE_PIXELS = 400_000_000
MAX_SIDE = 12000          # obří fotka se zmenší (víc než 12 000 bodů na straně nic nepřidá a stojí paměť)
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".gif", ".jfif"}


@dataclass
class Source:
    rgb: np.ndarray                  # H × W × 3, uint8
    dpi: float
    index: int
    origin: str                      # "obrazek", "pdf-obrazek", "pdf-vykresleni"
    text_layer: str = ""             # text, který PDF už má (u skenu jen k porovnání, nikdy se nebere za pravdu)
    info: dict = field(default_factory=dict)
    layer: dict | None = None        # digitální stránka: řádky, linky a obrázky z vrstvy PDF (D-026), OCR se nepouští


def _limit(img: Image.Image) -> Image.Image:
    k = MAX_SIDE / max(img.size)
    if k < 1:
        img = img.resize((round(img.width * k), round(img.height * k)), Image.Resampling.LANCZOS)
    return img


def _dpi(img: Image.Image) -> float:
    d = img.info.get("dpi")
    try:
        v = float(d[0]) if d else 0.0
    except (TypeError, ValueError, IndexError):
        v = 0.0
    return v if 50 <= v <= 1200 else 0.0          # 72 nebo 96 od fotoaparátu nic neříká; odhadne se z písma


def load_image(path: str) -> list[Source]:
    out = []
    with Image.open(path) as im:
        n = getattr(im, "n_frames", 1)
        for i in range(n):
            im.seek(i)
            fr = ImageOps.exif_transpose(im) if i == 0 else im
            dpi = _dpi(im)
            rgb = _limit(fr.convert("RGB"))
            out.append(Source(np.asarray(rgb).copy(), dpi, i, "obrazek"))
    return out


def _placed_image(page):
    """Stránka tvořená jedním velkým obrázkem → (RGB v původním rozlišení i s otočením, DPI, levý horní roh obrázku na
    stránce v bodech) nebo None."""
    import pymupdf
    if page.rotation:
        return None
    infos = [i for i in page.get_image_info(xrefs=True) if i.get("xref")]
    if len(infos) != 1:
        return None
    info = infos[0]
    bbox = pymupdf.Rect(info["bbox"])
    if abs(bbox & page.rect) < 0.5 * abs(page.rect):
        return None
    try:
        pix = pymupdf.Pixmap(page.parent, info["xref"])
        if pix.alpha or pix.n != 3:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    except Exception:
        return None
    raw = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    w, h = raw.size
    a, b, c, d, e, f = info["transform"]
    z = math.sqrt(w * h / max(1.0, bbox.width * bbox.height))
    if abs(b) < 1e-6 and abs(c) < 1e-6 and a > 0 and d > 0:
        return np.asarray(raw).copy(), 72 * z, bbox.x0, bbox.y0
    size = (max(1, round(bbox.width * z)), max(1, round(bbox.height * z)))
    m = [[a / w * z, c / h * z, (e - bbox.x0) * z], [b / w * z, d / h * z, (f - bbox.y0) * z]]
    det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
    if abs(det) < 1e-12:
        return None
    ia, ib, ic, id_ = m[1][1] / det, -m[0][1] / det, -m[1][0] / det, m[0][0] / det
    inv = (ia, ib, -(ia * m[0][2] + ib * m[1][2]), ic, id_, -(ic * m[0][2] + id_ * m[1][2]))
    canvas = raw.transform(size, Image.Transform.AFFINE, inv, Image.Resampling.BICUBIC)
    edge = raw.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    mask = Image.new("L", raw.size, 255).transform(size, Image.Transform.AFFINE, inv, Image.Resampling.NEAREST)
    canvas = Image.composite(canvas, Image.new("RGB", size, edge), mask)
    return np.asarray(_limit(canvas)).copy(), 72 * z, bbox.x0, bbox.y0


def load_pdf(path: str, pages: list[int] | None = None, password: str = "", use_layer: bool = True) -> list[Source]:
    import pymupdf
    out = []
    with pymupdf.open(path) as doc:
        if doc.needs_pass and not doc.authenticate(password):
            raise PermissionError("PDF je zamčené heslem")
        for i in range(doc.page_count) if pages is None else pages:
            page = doc[i]
            text = page.get_text("text").strip()
            kind = textlayer.classify(page)
            placed = _placed_image(page) if not text else None
            if placed is not None:
                rgb, dpi, x0, y0 = placed
                out.append(Source(rgb, dpi, i, "pdf-obrazek", text, {"vrstva": kind, "body": {"x0": x0, "y0": y0, "w": page.rect.width,
                                                                                  "h": page.rect.height}}))
                continue
            pix = page.get_pixmap(dpi=300, alpha=False)
            rgb = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].copy()
            src = Source(rgb, 300.0, i, "pdf-vykresleni", text,
                         {"vrstva": kind, "body": {"x0": 0.0, "y0": 0.0, "w": page.rect.width, "h": page.rect.height}})
            if kind["vrstva"] == "digitalni" and use_layer:
                src.layer = textlayer.extract(page, 300.0)
                src.origin = "pdf-text"
            out.append(src)
    return out


def load(path: str, pages: list[int] | None = None, use_layer: bool = True) -> list[Source]:
    """use_layer=False: i digitální stránku číst z obrazu (měření OCR proti vrstvě, ruční volba „číst z obrazu“)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return load_pdf(path, pages, use_layer=use_layer)
    if ext in IMAGE_EXT or not ext:
        src = load_image(path)
        return src if pages is None else [s for s in src if s.index in pages]
    raise ValueError(f"Neznámý formát: {ext}")
