# Měření na skutečných dokumentech

Generuje `python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md` (dokumenty a pravda jsou soukromé,
repo `OCR-testdata`; tady jen souhrnná čísla bez názvů a obsahu). Metriky jako `docs/MERENI.md`; slova F1,
čísla a dvojice jako PDF-boy `tests/real_bench.py`. Druhy: *sken* = sken mobilní aplikací, *foto* = fotka
mobilem na stole.

## Profil plny

OCR-boy 0.3.1, 2026-12-10 02:15, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.240 %** (cíl ≤ 0,1 %), slova F1 94.8 %, čísla 93.8 %, falešná čísla 19 (z toho tichá 2).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 99.04 | **0.073** | 5.4 | 96.8 | 97.1 | 4 | 0 | 95 / 95 / 63 | 7.7 |
| sken | 3 | 97.20 | **0.628** | 14.4 | 90.3 | 88.2 | 15 | 2 | 81 / 81 / 80 | 5.9 |
| **celkem** | 6 | 98.49 | **0.240** | 8.1 | 94.8 | 93.8 | 19 | 2 | 88 / 88 / 71 | 6.8 |

## Profil rychly

OCR-boy 0.3.1, 2026-12-10 02:15, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.446 %** (cíl ≤ 0,1 %), slova F1 94.2 %, čísla 90.1 %, falešná čísla 25 (z toho tichá 8).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 98.87 | **0.196** | 7.6 | 95.4 | 91.2 | 12 | 3 | 89 / 88 / 62 | 3.7 |
| sken | 3 | 97.14 | **1.028** | 20.0 | 91.5 | 88.2 | 13 | 5 | 82 / 82 / 80 | 3.0 |
| **celkem** | 6 | 98.35 | **0.446** | 11.3 | 94.2 | 90.1 | 25 | 8 | 86 / 85 / 71 | 3.4 |

