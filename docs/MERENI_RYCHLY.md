# Měření OCR-boy na vymyšlených stránkách

Profil **rychly** (D-022). Vygenerováno `python tests/bench.py` dne 2026-12-09 16:33; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.09 %, **tichá chybovost 1.910 %** (cíl ≤ 0,1 %), označeno slov 7.4 % (cíl ≤ 5 %), čísla 93.1 %, tichá chybná čísla 34, 2.8 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 96.89 | **2.305** | 6.7 | 92.4 | 3 | 84.6 | 100.0 | 2993 | 2.8 |
| dpi100 | 4 | 99.41 | **0.432** | 1.0 | 97.5 | 7 | 97.2 | 100.0 | 3931 | 2.3 |
| foto | 4 | 99.57 | **0.331** | 1.8 | 99.4 | 0 | 97.2 | 58.8 | 3931 | 2.5 |
| jpeg150 | 4 | 96.51 | **2.577** | 3.9 | 91.1 | 2 | 73.7 | 100.0 | 3492 | 2.2 |
| kopie | 4 | 92.98 | **3.522** | 21.6 | 86.0 | 5 | 48.0 | 86.7 | 3492 | 2.9 |
| otoceno | 4 | 98.05 | **1.231** | 2.7 | 93.6 | 3 | 75.0 | 100.0 | 3492 | 4.8 |
| sklon2 | 4 | 99.47 | **0.407** | 1.0 | 99.4 | 1 | 99.1 | 100.0 | 3931 | 3.1 |
| sklon7 | 4 | 96.89 | **2.706** | 3.0 | 93.3 | 8 | 87.2 | 100.0 | 2993 | 2.5 |
| vybledle | 4 | 95.49 | **3.441** | 6.5 | 93.3 | 5 | 85.1 | 100.0 | 2993 | 2.4 |
| zvlneni | 4 | 94.02 | **3.308** | 26.6 | 86.7 | 0 | 33.3 | 87.5 | 2993 | 2.8 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.27 | **0.198** | 3.7 | 99.1 | 0 | — | 89.4 | 10104 | 4.4 |
| dopis | 7 | 99.33 | **0.295** | 1.4 | 100.0 | 7 | — | 90.5 | 6110 | 2.6 |
| formular | 6 | 99.18 | **0.283** | 7.2 | 98.2 | 1 | 90.7 | 100.0 | 3177 | 2.3 |
| lab | 7 | 82.66 | **12.358** | 23.4 | 69.9 | 22 | 42.2 | 85.7 | 3973 | 2.7 |
| tabulka | 7 | 97.76 | **1.392** | 13.1 | 94.7 | 1 | 77.7 | 100.0 | 5749 | 2.9 |
| tabulka_bez | 7 | 99.28 | **0.702** | 1.5 | 99.0 | 3 | 97.6 | 100.0 | 5128 | 2.3 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 97.70 | **1.583** | 3.6 | 94.4 | 14 | 77.5 | 92.3 | 16737 | 2.6 |
| serif | 20 | 96.51 | **2.222** | 11.0 | 91.8 | 20 | 74.3 | 92.1 | 17504 | 3.1 |
