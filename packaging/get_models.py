"""Stáhne modely pro OCR do složky models/ a ověří jejich otisk SHA-256.

    python packaging/get_models.py

Spouští se při sestavení a před testy. Aplikace sama na síť nesmí a modely si nikdy nestahuje.

| Soubor | Co | Licence |
|---|---|---|
| tessdata/ces, eng | Tesseract, sada tessdata_best 4.1.0 (čeština, angličtina) | Apache-2.0 |
| tessdata/osd | Tesseract, určení otočení stránky (tessdata 4.1.0) | Apache-2.0 |
| tessdata_fast/ces | Tesseract, sada tessdata_fast 4.1.0 (čeština) – rychlý profil (D-022) | Apache-2.0 |
| paddle/latin_rec | PP-OCRv5 latin mobile rec (ONNX), 32 latinkových jazyků vč. češtiny | Apache-2.0 |
| paddle/det_mobile | PP-OCRv5 mobile det (ONNX), hledání oblastí textu | Apache-2.0 |
"""
from __future__ import annotations

import hashlib
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESS = "https://raw.githubusercontent.com/tesseract-ocr/"
HF = "https://huggingface.co/PaddlePaddle/"
FILES = [
    ("tessdata/ces.traineddata", TESS + "tessdata_best/4.1.0/ces.traineddata",
     "d821773116d3c4e0360ea750066436c60ae45af02c39da3a840a543d761b3f41"),
    ("tessdata/eng.traineddata", TESS + "tessdata_best/4.1.0/eng.traineddata",
     "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba"),
    ("tessdata_fast/ces.traineddata", TESS + "tessdata_fast/4.1.0/ces.traineddata",
     "934bcaf97ef3348413263331131c9fa7f55f30db333c711929c124fb635f7e1b"),
    ("tessdata/osd.traineddata", TESS + "tessdata/4.1.0/osd.traineddata",
     "e19f2ae860792fdf372cf48d8ce70ae5da3c4052962fe22e9de1f680c374bb0e"),
    ("paddle/latin_rec.onnx", HF + "latin_PP-OCRv5_mobile_rec_onnx/resolve/main/inference.onnx",
     "7888113072263cb471b93f66dd5e2ad70548dc526fa1ace760d0d973dd121498"),
    ("paddle/latin_rec.yml", HF + "latin_PP-OCRv5_mobile_rec_onnx/resolve/main/inference.yml",
     "0bbe984570f597af3638e50bdf2e8276f3ab26a61966096538b3b0d1849f5c84"),
    ("paddle/det_mobile.onnx", HF + "PP-OCRv5_mobile_det_onnx/resolve/main/inference.onnx",
     "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d"),
]
NOTE = """Modely pro OCR-boy (stahuje packaging/get_models.py, otisky SHA-256 tamtéž)

tessdata/ces, eng: Tesseract tessdata_best 4.1.0, Apache-2.0, https://github.com/tesseract-ocr/tessdata_best
tessdata/osd: Tesseract tessdata 4.1.0, Apache-2.0, https://github.com/tesseract-ocr/tessdata
tessdata_fast/ces: Tesseract tessdata_fast 4.1.0, Apache-2.0, https://github.com/tesseract-ocr/tessdata_fast
paddle/latin_rec: PaddlePaddle latin_PP-OCRv5_mobile_rec (ONNX), Apache-2.0,
  https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec_onnx
paddle/det_mobile: PaddlePaddle PP-OCRv5_mobile_det (ONNX), Apache-2.0,
  https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx
"""


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(dest: str | None = None) -> int:
    out = dest or os.path.join(ROOT, "models")
    for rel, url, digest in FILES:
        path = os.path.join(out, rel)
        if os.path.isfile(path) and sha(path) == digest:
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print("stahuji", rel, flush=True)
        data = urllib.request.urlopen(url, timeout=300).read()
        if hashlib.sha256(data).hexdigest() != digest:
            print("CHYBA: otisk nesouhlasí:", rel)
            return 1
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    with open(os.path.join(out, "LICENCE.txt"), "w", encoding="utf-8") as f:
        f.write(NOTE)
    print("modely:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
