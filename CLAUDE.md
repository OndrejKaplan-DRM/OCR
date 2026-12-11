# Pravidla pro každou sešnu (OCR-boy)

Krátké schválně. Podrobnosti v `docs/`.

## Na začátku

1. Přečti `docs/STAV.md` (oddíl „Kde začít příště“), `TODO.md`, `.std/lessons.md` a Varování v `.std/digest.md`.
2. `pip install --break-system-packages -r requirements.txt -r requirements-dev.txt` (PyMuPDF **1.28.2**, ne 2.x), pak
   `python packaging/get_models.py` (modely do `models/`, bez nich testy motorů přeskočí).
3. `python3 <STANDARDS>/scripts/std.py session start "co dnes" --repo .` – jako **první** příkaz sešny (repo STANDARDS připoj přes
   `add_repo`; `std.py` je i v uloženém skillu `sw-standardy`).

Paměť projektu je v repu: stav `docs/STAV.md`, rozhodnutí `docs/DECISIONS.md`, průběh a slepé uličky `.std/journal.jsonl`
(výtah `.std/digest.md`), ověřená pravidla `.std/lessons.md`, plán `docs/PLAN.md`, research `docs/RESEARCH.md`.

## Kde co je

| Otázka | Soubor |
|---|---|
| Zadání doslova | `docs/ZADANI.md` |
| Mapa poslední sešny (předávka) | `docs/PREDAVKA_2026-12-11.md` (plná verze v projektu claude.ai) |
| Plán, use casy, etapy, konzilium, FAQ | `docs/PLAN.md` |
| Co je hotové a co ověřené kde | `docs/STAV.md` |
| Čísla přesnosti (tichá chybovost, označeno, čísla, buňky) | `docs/MERENI.md` (generuje `python tests/bench.py`), rychlý profil `docs/MERENI_RYCHLY.md` |
| Přesnost na Ondřejových skutečných dokumentech | `docs/MERENI_SKUTECNE.md` (`OCR_TESTDATA=… python tests/bench_real.py [--profil rychly] --zapsat …`) |
| Profily plný / rychlý (D-022) | `core/pipeline.py` → `PROFILES`; CLI `--profil rychly` |
| Proč je to takhle | `docs/DECISIONS.md`, `.std/journal.jsonl` |
| Kde je který modul | `docs/MAP.md` (generuje `std.py map`) |
| Celý běh stránky | `src/ocrboy/core/pipeline.py` |
| Fotky: narovnání listu a jeho pojistky, prohnuté řádky (D-030) | `core/photo.py`, `core/prep.py`, `core/dewarp.py` |
| Digitální PDF bez OCR: textová vrstva, linky z kresby (D-026) | `core/textlayer.py`, `core/digital.py` |
| Formulář bez linek ve Wordu, Excelu a textu podle polohy ve zdroji (D-028) | `export/form.py`, `export/docx_out.py` |
| Hlasování motorů, váhy, naučené dvojice | `core/vote.py`, `data/pairs.json` (`python tests/bench.py --kalibrace`) |
| Rozvržení (tabulky, sloupce, odstavce) | `core/layout.py` |
| Typografie (účaří, třídy velikostí, tučné, vodítka) a sazba výstupu | `core/typo.py`, `ui/typeset.py`; snímky `tests/snap.py` |
| Kontrolní součty, IČO, účet, IBAN, data | `core/sums.py` |
| Průchod naživo, karta s kolečkem, přehrání; lupa a vodítka | `ui/viz.py`, `ui/busy.py`, `ui/live.py`; `ui/overlays.py` |
| Ondřejovy skutečné dokumenty (soukromé) | repo `OndrejKaplan-DRM/OCR-testdata` (jen přes `add_repo`, ověřit `.private`) |

## Stavba

- `src/ocrboy/core/` – jádro **bez Qt**, vše testovatelné bez okna. `src/ocrboy/export/` – výstupy. `src/ocrboy/ui/` – okno.
- Okno jádro nenačítá: pouští `ocrboy.cli … --json` jako proces (start okna se nezatíží; PDF-boy může jádro volat stejně).

## Pravidla

- **Nejdřív měření, pak ladění:** změna v rozpoznávání → `python tests/bench.py` a porovnat souhrn v `docs/MERENI.md`
  (tichá chybovost, označeno, čísla, buňky, odstavce). Kalibrace se učí na písmech dejavu + mono a měří na sans + serif.
- Číslice se nikdy nerozhodují potichu (neshoda v číslu = označit).
- Repo je veřejné: žádné skutečné dokumenty, jména ani údaje třetích osob. Zkušební stránky vyrábí `tests/gen_cases.py`.
  Ondřejovy dokumenty jsou v soukromém repu `OCR-testdata`; pracovní výstupy jen do `/home/claude/ocr-private/` mimo repa.
- Aplikace nesmí použít síť. Modely stahuje jen `packaging/get_models.py` (sestavení a vývoj).
- Výstupy jsou vždy nové soubory, originál se nemění.
- Deník při události: `std.py log dec|bug|exp|warn|win` hned (i neúspěšný pokus s čísly mezikroků).
- Před commitem: `python -m pytest tests -q` a `std.py check . --ratchet`. Moduly do 600 řádků.
- Commity jako `Kristína (Claude) <noreply@anthropic.com>` s atribučními řádky ze systémové připomínky.

## Ondřej (zadavatel a jediný uživatel)

- Česky, tyká; vývojářka je Kristína (ženský rod). Rozhodnutí nabízet jako rychlé volby („1a 2b“) s doporučením. Nepochlebovat.
- Vzhled jako PDF-boy (moderní, hustý, bez podbízení); důležité na ráně, zbytek na 2–3 kliknutí. Cílový stroj T460 (i5-6200U, 8 GB).
- Neptat se na technické parametry; údaj má ukázat aplikace sama. Ptát se na to, co vidí.

## Standardy

Projekt je připojen ke [STANDARDS](https://github.com/OndrejKaplan-DRM/STANDARDS) (skill `sw-standardy`), etapa v `project.json`.
`std.py session start` / `session end`; na konci každé sešny zkopíruj `.std/journal.jsonl` do `STANDARDS/denik/journal/ocr.jsonl`
(spojením, ne přepsáním), vygeneruj `denik/global.md`, commit a push.

## Na konci

Aktualizuj `docs/STAV.md` („Kde začít příště“) a `TODO.md`, `std.py session end "shrnutí"`, deník do STANDARDS, commit, push.
