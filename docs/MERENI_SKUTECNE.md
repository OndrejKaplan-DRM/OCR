# Měření na skutečných dokumentech

Generuje `python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md` (dokumenty a pravda jsou soukromé,
repo `OCR-testdata`; tady jen souhrnná čísla bez názvů a obsahu). Metriky jako `docs/MERENI.md`; slova F1,
čísla a dvojice jako PDF-boy `tests/real_bench.py`. Druhy: *sken* = sken mobilní aplikací, *foto* = fotka
mobilem na stole.

## Profil plny

OCR-boy 0.2.1, 2026-12-09 14:04, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.977 %** (cíl ≤ 0,1 %), slova F1 93.3 %, čísla 88.0 %, falešná čísla 22 (z toho tichá 21).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 98.75 | **0.318** | 5.1 | 96.1 | 93.2 | 10 | 7 | 89 / 88 / 62 | 9.1 |
| sken | 3 | 95.95 | **2.513** | 17.6 | 87.0 | 79.0 | 12 | 14 | 71 / 71 / 70 | 5.7 |
| **celkem** | 6 | 97.91 | **0.977** | 8.9 | 93.3 | 88.0 | 22 | 21 | 81 / 80 / 66 | 7.4 |
