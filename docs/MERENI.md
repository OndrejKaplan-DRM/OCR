# Měření OCR-boy na vymyšlených stránkách

Vygenerováno `python tests/bench.py` (Tesseract bez alternativ LSTM, D-024) dne 2026-12-09 14:22; stránky z `tests/gen_cases.py`, poškození z `tests/damage.py`. Jsou to vymyšlené dokumenty – skutečné skeny mají jiná písma, razítka přes text a ruční poznámky.

**Celkem 40 stran, 34241 znaků:** znaky 97.63 %, **tichá chybovost 1.504 %** (cíl ≤ 0,1 %), označeno slov 7.0 % (cíl ≤ 5 %), čísla 93.1 %, tichá chybná čísla 18, 6.2 s na stranu.

Tichá chybovost = chybné znaky, které nástroj neoznačil, / všechny znaky. Označeno = slova ke kontrole.

### Podle poškození

| poskozeni | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| cisty | 4 | 98.26 | **1.203** | 4.3 | 97.1 | 0 | 92.8 | 100.0 | 2993 | 6.5 |
| dpi100 | 4 | 99.62 | **0.382** | 0.7 | 100.0 | 4 | 98.1 | 100.0 | 3931 | 5.3 |
| foto | 4 | 99.34 | **0.407** | 2.8 | 98.7 | 2 | 98.1 | 47.1 | 3931 | 6.0 |
| jpeg150 | 4 | 96.91 | **2.176** | 3.4 | 93.0 | 3 | 75.0 | 100.0 | 3492 | 5.6 |
| kopie | 4 | 92.90 | **3.408** | 24.4 | 65.6 | 4 | 28.3 | 66.7 | 3492 | 5.3 |
| otoceno | 4 | 98.05 | **1.346** | 3.1 | 94.9 | 0 | 75.0 | 100.0 | 3492 | 7.8 |
| sklon2 | 4 | 99.67 | **0.280** | 0.7 | 100.0 | 0 | 99.1 | 100.0 | 3931 | 7.2 |
| sklon7 | 4 | 99.06 | **0.702** | 2.4 | 99.0 | 2 | 92.8 | 100.0 | 2993 | 6.9 |
| vybledle | 4 | 95.39 | **3.375** | 7.5 | 92.9 | 2 | 80.5 | 100.0 | 2993 | 5.9 |
| zvlneni | 4 | 96.16 | **2.439** | 20.9 | 87.6 | 1 | 31.8 | 100.0 | 2993 | 5.5 |

### Podle druhu dokumentu

| druh | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| clanek | 6 | 99.21 | **0.386** | 3.0 | 99.1 | 1 | — | 84.8 | 10104 | 8.0 |
| dopis | 7 | 99.13 | **0.458** | 1.2 | 100.0 | 4 | — | 85.7 | 6110 | 6.3 |
| formular | 6 | 98.08 | **0.850** | 7.7 | 92.7 | 2 | 85.8 | 100.0 | 3177 | 5.8 |
| lab | 7 | 87.59 | **8.231** | 22.5 | 77.1 | 10 | 42.5 | 100.0 | 3973 | 5.3 |
| tabulka | 7 | 98.12 | **1.357** | 11.2 | 92.1 | 1 | 76.2 | 100.0 | 5749 | 6.7 |
| tabulka_bez | 7 | 99.69 | **0.312** | 2.0 | 99.8 | 0 | 98.5 | 92.9 | 5128 | 5.3 |

### Podle písma

| pismo | případů | znaky % | **tichá chybovost %** | označeno slov % | čísla % | tichá čísla | buňky % | odstavce % | znaků | s/str |
|---|---|---|---|---|---|---|---|---|---|---|
| sans | 20 | 97.97 | **1.261** | 4.8 | 92.3 | 8 | 74.9 | 92.3 | 16737 | 5.9 |
| serif | 20 | 97.31 | **1.737** | 9.0 | 93.8 | 10 | 75.1 | 85.7 | 17504 | 6.4 |
