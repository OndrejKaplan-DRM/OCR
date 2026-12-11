"""`nastroj.json` pro sadu `Boy\\` (PDF-boy, PicsViewer, Paint-Boy …): kdo jsem, co umím a jak mě zavolat.

Nástroje leží vedle sebe ve složce `Boy\\` (každý ve své podsložce) a nabídku „Otevřít v…“ skládají z `nastroj.json`
sourozenců – bez registru, přenosně (Ondřej 2026-12-11, „2a“; návrh v projektu claude.ai `Sada_Boy_spoluprace`).
Soubor vyrábí `build.py` z této funkce, verze jde z `__version__` (jeden zdroj pravdy)."""
from __future__ import annotations

from . import __version__
from .core import contract
from .core.load import IMAGE_EXT

INPUTS = sorted({".pdf", *IMAGE_EXT})


def describe() -> dict:
    return {
        "id": "ocr-boy",
        "nazev": "OCR-boy",
        "verze": __version__,
        "osa": "dobry",                                    # perfekcionistický nástroj; profil rychly pro ostatní
        "okno": "OCRboy.exe",
        "cli": "OCRboy-cli.exe",
        "smlouva": contract.VERSION,
        "slovesa": [
            {"id": "precist", "popis": "Přečíst text do Wordu a Excelu", "pripony": INPUTS, "okno": True,
             "argumenty": ["{soubor}"]},
            {"id": "prevod", "popis": "Převést na Word a Excel bez okna", "pripony": INPUTS,
             "argumenty": ["prevod", "{soubor}", "--docx", "--xlsx"]},
            {"id": "model", "popis": "Model textu pro jiný nástroj (smlouva, docs/SMLOUVA.md)", "pripony": INPUTS,
             "argumenty": ["prevod", "{soubor}", "--proces", "{vystup}", "--profil", "rychly"]},
        ],
    }
