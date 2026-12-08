# Měření OCR-boy na vymyšlených stránkách

Vygenerováno `python tests/bench.py` dne 2026-12-09 00:21; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.61 %, **tichá chybovost 1.530 %** (cíl ≤ 0,1 %), označeno slov 7.1 % (cíl ≤ 5 %), čísla 93.1 %, tichá chybná čísla 18, 6.6 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 98.20 | **1.270** | 4.5 | 97.1 | 0 | 92.3 | 100.0 | 2993 | 6.6 |
| dpi100 | 4 | 99.59 | **0.407** | 0.7 | 100.0 | 4 | 98.1 | 100.0 | 3931 | 5.8 |
| foto | 4 | 99.36 | **0.407** | 2.8 | 98.7 | 2 | 98.1 | 47.1 | 3931 | 6.5 |
| jpeg150 | 4 | 96.91 | **2.176** | 3.5 | 93.0 | 3 | 75.0 | 100.0 | 3492 | 5.8 |
| kopie | 4 | 92.93 | **3.436** | 25.0 | 65.6 | 4 | 28.9 | 66.7 | 3492 | 5.5 |
| otoceno | 4 | 97.97 | **1.460** | 3.1 | 94.9 | 0 | 75.0 | 100.0 | 3492 | 8.9 |
| sklon2 | 4 | 99.64 | **0.305** | 0.9 | 100.0 | 0 | 99.1 | 100.0 | 3931 | 7.7 |
| sklon7 | 4 | 99.06 | **0.702** | 2.4 | 99.0 | 2 | 92.8 | 100.0 | 2993 | 6.7 |
| vybledle | 4 | 95.22 | **3.375** | 7.3 | 92.9 | 2 | 80.5 | 87.5 | 2993 | 6.2 |
| zvlneni | 4 | 96.22 | **2.439** | 20.6 | 87.6 | 1 | 31.8 | 100.0 | 2993 | 6.1 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.21 | **0.396** | 3.1 | 99.1 | 1 | — | 84.8 | 10104 | 8.9 |
| dopis | 7 | 99.15 | **0.491** | 1.1 | 100.0 | 4 | — | 81.0 | 6110 | 6.8 |
| formular | 6 | 98.14 | **0.818** | 7.7 | 93.3 | 2 | 85.8 | 100.0 | 3177 | 5.9 |
| lab | 7 | 87.39 | **8.356** | 22.6 | 76.7 | 10 | 42.7 | 100.0 | 3973 | 5.6 |
| tabulka | 7 | 98.10 | **1.357** | 11.4 | 92.1 | 1 | 76.2 | 100.0 | 5749 | 6.7 |
| tabulka_bez | 7 | 99.65 | **0.351** | 2.2 | 99.8 | 0 | 98.3 | 92.9 | 5128 | 5.8 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 97.91 | **1.338** | 4.9 | 92.2 | 8 | 74.9 | 90.8 | 16737 | 6.4 |
| serif | 20 | 97.32 | **1.714** | 9.0 | 93.9 | 10 | 75.1 | 85.7 | 17504 | 6.8 |
