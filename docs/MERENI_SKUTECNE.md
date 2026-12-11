# Měření na skutečných dokumentech

Generuje `python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md` (dokumenty a pravda jsou soukromé,
repo `OCR-testdata`; tady jen souhrnná čísla bez názvů a obsahu). Metriky jako `docs/MERENI.md`; slova F1,
čísla a dvojice jako PDF-boy `tests/real_bench.py`. Druhy: *sken* = sken mobilní aplikací, *foto* = fotka
mobilem na stole.

## Profil plny

OCR-boy 0.7.0, 2026-12-11 07:17, Linux (4 jádra), 48 stran, 91468 znaků, 16198 slov, 1930 čísel, 290 dvojic. **Tichá chybovost 2.207 %** (cíl ≤ 0,1 %), slova F1 91.2 %, čísla 90.7 %, falešná čísla 367 (z toho tichá 64).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 25 | 98.75 | **0.401** | 5.4 | 96.3 | 96.8 | 67 | 7 | 95 / 95 / 62 | 10.5 |
| sken | 3 | 97.20 | **0.628** | 14.6 | 90.3 | 88.2 | 15 | 2 | 81 / 81 / 80 | 6.2 |
| sken100 | 11 | 95.19 | **1.102** | 11.5 | 92.1 | 87.7 | 104 | 20 | 86 / 86 / 71 | 8.6 |
| sken100-formular | 7 | 65.39 | **14.039** | 40.8 | 64.0 | 66.1 | 181 | 35 | 0 / 0 / 0 | 11.2 |
| sken200 | 2 | 97.65 | **1.647** | 7.0 | 94.7 | 100.0 | 0 | 0 | 0 / 0 / 0 | 8.5 |
| **celkem** | 48 | 93.93 | **2.207** | 12.1 | 91.2 | 90.7 | 367 | 64 | 88 / 88 / 71 | 9.8 |

## Profil rychly

OCR-boy 0.3.1, 2026-12-10 02:15, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.446 %** (cíl ≤ 0,1 %), slova F1 94.2 %, čísla 90.1 %, falešná čísla 25 (z toho tichá 8).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 98.87 | **0.196** | 7.6 | 95.4 | 91.2 | 12 | 3 | 89 / 88 / 62 | 3.7 |
| sken | 3 | 97.14 | **1.028** | 20.0 | 91.5 | 88.2 | 13 | 5 | 82 / 82 / 80 | 3.0 |
| **celkem** | 6 | 98.35 | **0.446** | 11.3 | 94.2 | 90.1 | 25 | 8 | 86 / 85 / 71 | 3.4 |

