# Měření OCR-boy na vymyšlených stránkách

Vygenerováno `python tests/bench.py` dne 2026-12-08 22:23; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.51 %, **tichá chybovost 1.641 %** (cíl ≤ 0,1 %), označeno slov 6.9 % (cíl ≤ 5 %), čísla 92.7 %, tichá chybná čísla 19, 6.1 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 98.20 | **1.236** | 4.7 | 97.1 | 0 | 92.3 | 100.0 | 2993 | 6.2 |
| dpi100 | 4 | 99.39 | **0.611** | 0.7 | 98.7 | 3 | 97.2 | 100.0 | 3931 | 5.4 |
| foto | 4 | 98.96 | **0.941** | 1.3 | 97.5 | 3 | 96.3 | 47.1 | 3931 | 5.5 |
| jpeg150 | 4 | 96.91 | **2.176** | 3.5 | 93.0 | 3 | 75.0 | 100.0 | 3492 | 5.3 |
| kopie | 4 | 92.93 | **3.436** | 25.0 | 65.6 | 4 | 28.9 | 66.7 | 3492 | 5.0 |
| otoceno | 4 | 97.97 | **1.460** | 3.1 | 94.9 | 0 | 75.0 | 100.0 | 3492 | 8.4 |
| sklon2 | 4 | 99.39 | **0.560** | 0.9 | 98.7 | 1 | 98.1 | 100.0 | 3931 | 7.1 |
| sklon7 | 4 | 99.06 | **0.702** | 2.4 | 99.0 | 2 | 92.8 | 100.0 | 2993 | 6.2 |
| vybledle | 4 | 95.22 | **3.375** | 7.3 | 92.9 | 2 | 80.5 | 87.5 | 2993 | 6.2 |
| zvlneni | 4 | 96.22 | **2.439** | 20.6 | 87.6 | 1 | 31.8 | 100.0 | 2993 | 5.5 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.21 | **0.396** | 3.1 | 99.1 | 1 | — | 84.8 | 10104 | 8.5 |
| dopis | 7 | 99.00 | **0.704** | 0.9 | 100.0 | 2 | — | 81.0 | 6110 | 6.0 |
| formular | 6 | 97.36 | **1.605** | 7.1 | 89.7 | 5 | 84.0 | 100.0 | 3177 | 5.1 |
| lab | 7 | 87.39 | **8.356** | 22.6 | 76.7 | 10 | 42.7 | 100.0 | 3973 | 5.2 |
| tabulka | 7 | 98.10 | **1.357** | 11.4 | 92.1 | 1 | 76.2 | 100.0 | 5749 | 6.3 |
| tabulka_bez | 7 | 99.65 | **0.351** | 1.8 | 99.8 | 0 | 98.0 | 92.9 | 5128 | 5.5 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 97.76 | **1.482** | 4.8 | 91.4 | 11 | 74.4 | 90.8 | 16737 | 5.9 |
| serif | 20 | 97.27 | **1.794** | 8.8 | 93.9 | 8 | 75.0 | 85.7 | 17504 | 6.3 |
