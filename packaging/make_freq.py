"""Sestavení: četnosti českých slov s i/í pro core/accents.py (D-032) → src/ocrboy/data/ces_freq_i.txt.gz.

Spouští se jen při vývoji (`pip install wordfreq`, pak `python packaging/make_freq.py`); aplikace čte hotový soubor bez sítě.
Data: wordfreq 3.x (Robyn Speer a kol.), četnosti pod licencí CC BY-SA 4.0 – viz src/ocrboy/data/README.md."""
from __future__ import annotations

import gzip
import os

from wordfreq import top_n_list, zipf_frequency

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "ocrboy", "data", "ces_freq_i.txt.gz")


def main() -> None:
    rows = []
    for w in top_n_list("cs", 700_000):
        if w.isalpha() and ("i" in w or "í" in w):
            z = zipf_frequency(w, "cs")
            if z >= 1.0:
                rows.append(f"{w}\t{z:.1f}")
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    print(len(rows), "slov →", OUT, os.path.getsize(OUT) // 1024, "kB")


if __name__ == "__main__":
    main()
