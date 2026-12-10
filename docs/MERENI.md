# Měření OCR-boy na vymyšlených stránkách

Vygenerováno `python tests/bench.py` dne 2026-12-10 22:05; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.97 %, **tichá chybovost 1.183 %** (cíl ≤ 0,1 %), označeno slov 8.1 % (cíl ≤ 5 %), čísla 94.2 %, tichá chybná čísla 17, 6.7 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 98.26 | **1.203** | 5.0 | 97.1 | 0 | 92.8 | 100.0 | 2993 | 6.9 |
| dpi100 | 4 | 99.62 | **0.356** | 0.9 | 100.0 | 4 | 98.1 | 100.0 | 3931 | 5.8 |
| foto | 4 | 99.49 | **0.331** | 2.9 | 98.7 | 2 | 98.1 | 47.1 | 3931 | 6.2 |
| jpeg150 | 4 | 96.88 | **2.119** | 4.4 | 93.0 | 3 | 75.0 | 100.0 | 3492 | 6.3 |
| kopie | 4 | 94.16 | **2.262** | 27.7 | 76.4 | 4 | 38.8 | 66.7 | 3492 | 5.8 |
| otoceno | 4 | 98.02 | **1.346** | 3.7 | 94.9 | 0 | 75.0 | 100.0 | 3492 | 9.1 |
| sklon2 | 4 | 99.67 | **0.254** | 0.9 | 100.0 | 0 | 99.1 | 100.0 | 3931 | 7.7 |
| sklon7 | 4 | 99.06 | **0.702** | 2.9 | 99.0 | 2 | 92.8 | 100.0 | 2993 | 7.1 |
| vybledle | 4 | 97.09 | **1.771** | 9.2 | 94.3 | 1 | 82.1 | 100.0 | 2993 | 6.3 |
| zvlneni | 4 | 96.73 | **1.938** | 23.2 | 87.6 | 1 | 32.3 | 100.0 | 2993 | 5.8 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.18 | **0.376** | 3.5 | 99.1 | 1 | — | 84.8 | 10104 | 8.7 |
| dopis | 7 | 99.23 | **0.376** | 1.3 | 100.0 | 4 | — | 85.7 | 6110 | 6.5 |
| formular | 6 | 98.96 | **0.661** | 8.9 | 95.8 | 2 | 88.9 | 100.0 | 3177 | 6.5 |
| lab | 7 | 88.87 | **6.569** | 25.7 | 77.8 | 9 | 43.2 | 100.0 | 3973 | 6.0 |
| tabulka | 7 | 98.71 | **0.800** | 13.5 | 94.3 | 1 | 78.5 | 100.0 | 5749 | 7.1 |
| tabulka_bez | 7 | 99.69 | **0.312** | 2.0 | 99.8 | 0 | 98.5 | 92.9 | 5128 | 5.6 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 98.07 | **1.052** | 5.6 | 93.7 | 8 | 76.5 | 92.3 | 16737 | 6.3 |
| serif | 20 | 97.87 | **1.308** | 10.4 | 94.6 | 9 | 76.2 | 85.7 | 17504 | 7.1 |
