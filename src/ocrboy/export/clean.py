"""Znaky, které Word a Excel unesou (zadání: „aby se tam nevyskytovaly invalidní znaky“).

XML 1.0 (DOCX, XLSX) zakazuje řídicí znaky 0x00–0x1F kromě tabulátoru a konců řádků, náhradní znaky (surrogates) a U+FFFE/FFFF;
Word pak hlásí „nečitelný obsah“. Excel navíc bere text začínající `=`, `+`, `-`, `@` jako vzorec. A buňka unese 32 767 znaků."""
from __future__ import annotations

import re
import unicodedata

_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f￾￿\ud800-\udfff]")
_LIGA = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "­": ""}
EXCEL_MAX = 32767


def text(s: str) -> str:
    """Bezpečný text pro DOCX/XLSX: bez zakázaných znaků, v normální formě NFC (č jako jeden znak, ne c + háček)."""
    s = unicodedata.normalize("NFC", s)
    for a, b in _LIGA.items():
        s = s.replace(a, b)
    return _BAD.sub("", s)


def cell(s: str) -> str:
    s = text(s)
    return s[:EXCEL_MAX]


_NUM = re.compile(r"^[-−]?\d{1,3}(?:[   ]\d{3})*(?:,\d+)?$|^[-−]?\d+(?:,\d+)?$")


def number(s: str) -> float | None:
    """Česky zapsané číslo („148 390,50“, „-3,2“, „7“) → float. Nula na začátku („0123“), data, kódy a víc čárek → None
    (zůstane textem, aby Excel nesmazal nuly a nepřevedl kód na číslo)."""
    t = s.strip()
    if not t or not _NUM.match(t):
        return None
    digits = t.lstrip("-−")
    if len(digits) > 1 and digits[0] == "0" and not digits.startswith("0,"):
        return None
    if len(re.sub(r"\D", "", t)) > 15:                 # víc než 15 číslic Excel zaokrouhlí (účty, kódy)
        return None
    v = float(t.replace("−", "-").replace(" ", "").replace(" ", "").replace(" ", "").replace(",", "."))
    return v


def decimals(s: str) -> int:
    return len(s.split(",")[1]) if "," in s else 0
