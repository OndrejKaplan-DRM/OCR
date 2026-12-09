# Měření na skutečných dokumentech

Generuje `python tests/bench_real.py --zapsat docs/MERENI_SKUTECNE.md` (dokumenty a pravda jsou soukromé,
repo `OCR-testdata`; tady jen souhrnná čísla bez názvů a obsahu). Metriky jako `docs/MERENI.md`; slova F1,
čísla a dvojice jako PDF-boy `tests/real_bench.py`. Druhy: *sken* = sken mobilní aplikací, *foto* = fotka
mobilem na stole.

## Profil rychly

OCR-boy 0.2.1, 2026-12-09 14:32, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.908 %** (cíl ≤ 0,1 %), slova F1 94.0 %, čísla 89.5 %, falešná čísla 24 (z toho tichá 12).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 98.82 | **0.367** | 6.7 | 95.3 | 90.7 | 12 | 5 | 88 / 86 / 62 | 3.6 |
| sken | 3 | 96.17 | **2.170** | 18.2 | 91.2 | 87.4 | 12 | 7 | 79 / 79 / 77 | 2.6 |
| **celkem** | 6 | 98.03 | **0.908** | 10.1 | 94.0 | 89.5 | 24 | 12 | 84 / 83 / 69 | 3.1 |

## Profil plny

OCR-boy 0.2.1, 2026-12-09 14:32, Linux (2 jádra), 6 stran, 5834 znaků, 1041 slov, 324 čísel, 239 dvojic. **Tichá chybovost 0.806 %** (cíl ≤ 0,1 %), slova F1 94.2 %, čísla 91.4 %, falešná čísla 19 (z toho tichá 14).

| druh | stran | znaky % | **tichá chybovost %** | označeno slov % | slova F1 % | čísla % | falešná čísla | tichá čísla | dvojice text / Word / Excel % | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| foto | 3 | 98.90 | **0.269** | 5.3 | 96.5 | 95.6 | 6 | 5 | 93 / 92 / 63 | 7.1 |
| sken | 3 | 96.06 | **2.056** | 20.1 | 89.2 | 84.0 | 13 | 9 | 77 / 77 / 76 | 5.1 |
| **celkem** | 6 | 98.05 | **0.806** | 9.7 | 94.2 | 91.4 | 19 | 14 | 85 / 85 / 69 | 6.1 |
