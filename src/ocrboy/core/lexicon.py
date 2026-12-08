"""Slovník češtiny (z Tesseractu, data/ces_words.txt.gz) pro rozhodnutí neshody motorů. Načte se líně, jednou za proces."""
from __future__ import annotations

import gzip
import os

_words: set[str] | None = None


def _load() -> set[str]:
    global _words
    if _words is None:
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "ces_words.txt.gz")
        with gzip.open(path, "rt", encoding="utf-8") as f:
            _words = {w.strip() for w in f if w.strip()}
    return _words


def valid(word: str) -> bool:
    """Slovo ve slovníku (i s velkým počátečním písmenem nebo celé velkými)."""
    w = _load()
    return word in w or word.lower() in w or word.capitalize() in w
