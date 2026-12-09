"""Motor A: Tesseract 5.5 (LSTM, tessdata_best, čeština se slovníkem) přes tesserocr.

Čte jeden řádek (psm 7) a vrací slova a znaky s polohou, jistotou a **alternativami** z LSTM (`lstm_choice_mode=2`).
Slovník (`valid_word`) je seznam slov vytažený z `ces.traineddata` (core/lexicon.py); tesserocr IsValidWord nemá."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from PIL import Image


@dataclass
class TChar:
    c: str
    p: float                                # jistota 0–1
    box: tuple[int, int, int, int]          # v bodech výřezu
    alts: list[tuple[str, float]] = field(default_factory=list)


@dataclass
class TWord:
    text: str
    box: tuple[int, int, int, int]
    p: float
    chars: list[TChar]
    bold: bool = False
    italic: bool = False


class Tess:
    def __init__(self, tessdata: str, lang: str = "ces", choices: bool = True):
        import tesserocr
        self.t = tesserocr
        self.api = tesserocr.PyTessBaseAPI(path=tessdata, lang=lang, psm=tesserocr.PSM.SINGLE_LINE,
                                           oem=tesserocr.OEM.LSTM_ONLY,
                                           variables={"lstm_choice_mode": "2" if choices else "0",
                                                      "preserve_interword_spaces": "0"})

    def close(self) -> None:
        self.api.End()

    def read_line(self, crop: np.ndarray, psm: int | None = None) -> list[TWord]:
        t = self.t
        self.api.SetPageSegMode(psm if psm is not None else t.PSM.SINGLE_LINE)
        self.api.SetImage(Image.fromarray(crop))
        self.api.Recognize()
        words: list[TWord] = []
        ri = self.api.GetIterator()
        if ri is None:
            return words
        cur: TWord | None = None
        for r in t.iterate_level(ri, t.RIL.SYMBOL):
            try:
                sym = r.GetUTF8Text(t.RIL.SYMBOL)
            except RuntimeError:                      # prázdný symbol (šum): tesserocr hází místo prázdného textu
                continue
            if not sym:
                continue
            if r.IsAtBeginningOf(t.RIL.WORD) or cur is None:
                bb = r.BoundingBox(t.RIL.WORD) or (0, 0, 0, 0)
                attrs = r.WordFontAttributes() or {}
                cur = TWord("", tuple(bb), r.Confidence(t.RIL.WORD) / 100.0, [],
                            bool(attrs.get("bold")), bool(attrs.get("italic")))
                words.append(cur)
            alts = []
            ci = r.GetChoiceIterator()
            for ch in ci:
                s = ch.GetUTF8Text()
                if s and s != sym:
                    alts.append((s, ch.Confidence() / 100.0))
            bb = r.BoundingBox(t.RIL.SYMBOL) or cur.box
            cur.chars.append(TChar(sym, r.Confidence(t.RIL.SYMBOL) / 100.0, tuple(bb), alts[:3]))
            cur.text += sym
        return [w for w in words if w.text.strip()]

    def valid_word(self, word: str) -> bool:
        from . import lexicon
        return lexicon.valid(word)
