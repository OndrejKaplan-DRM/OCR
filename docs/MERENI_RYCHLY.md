# Měření OCR-boy na vymyšlených stránkách

Profil **rychly** (D-022). Vygenerováno `python tests/bench.py` dne 2026-12-09 14:30; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.07 %, **tichá chybovost 2.074 %** (cíl ≤ 0,1 %), označeno slov 6.7 % (cíl ≤ 5 %), čísla 92.6 %, tichá chybná čísla 34, 3.2 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 96.89 | **2.305** | 6.5 | 92.4 | 3 | 84.6 | 100.0 | 2993 | 3.5 |
| dpi100 | 4 | 99.41 | **0.432** | 1.0 | 97.5 | 7 | 97.2 | 100.0 | 3931 | 2.6 |
| foto | 4 | 99.57 | **0.331** | 1.8 | 99.4 | 0 | 97.2 | 58.8 | 3931 | 2.5 |
| jpeg150 | 4 | 96.53 | **2.577** | 3.7 | 91.1 | 2 | 73.7 | 100.0 | 3492 | 2.7 |
| kopie | 4 | 92.50 | **4.296** | 20.2 | 80.9 | 5 | 43.4 | 86.7 | 3492 | 3.3 |
| otoceno | 4 | 98.08 | **1.231** | 2.6 | 93.6 | 3 | 75.0 | 100.0 | 3492 | 5.5 |
| sklon2 | 4 | 99.47 | **0.432** | 0.9 | 99.4 | 1 | 99.1 | 100.0 | 3931 | 3.6 |
| sklon7 | 4 | 96.89 | **2.740** | 2.5 | 93.3 | 8 | 87.2 | 100.0 | 2993 | 3.2 |
| vybledle | 4 | 96.19 | **3.007** | 6.2 | 93.3 | 5 | 85.1 | 100.0 | 2993 | 2.7 |
| zvlneni | 4 | 93.62 | **4.644** | 22.5 | 86.7 | 0 | 31.8 | 87.5 | 2993 | 2.4 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.29 | **0.198** | 3.5 | 99.1 | 0 | — | 89.4 | 10104 | 4.9 |
| dopis | 7 | 99.33 | **0.311** | 1.3 | 100.0 | 7 | — | 90.5 | 6110 | 3.1 |
| formular | 6 | 98.74 | **0.692** | 6.4 | 94.5 | 1 | 87.0 | 100.0 | 3177 | 2.6 |
| lab | 7 | 82.86 | **12.912** | 21.3 | 69.5 | 22 | 41.5 | 85.7 | 3973 | 2.8 |
| tabulka | 7 | 97.72 | **1.739** | 11.5 | 94.5 | 1 | 77.5 | 100.0 | 5749 | 3.2 |
| tabulka_bez | 7 | 99.28 | **0.702** | 1.4 | 99.0 | 3 | 97.6 | 100.0 | 5128 | 2.7 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 97.68 | **1.667** | 3.4 | 94.2 | 14 | 77.4 | 92.3 | 16737 | 3.0 |
| serif | 20 | 96.49 | **2.462** | 9.7 | 91.2 | 20 | 73.3 | 92.1 | 17504 | 3.4 |
