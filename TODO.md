# TODO

Seřazeno podle přínosu. Plán a etapy: `docs/PLAN.md`. Čísla: `docs/MERENI.md`.

## Teď (E0 → E1)

- [ ] **Ondřejova zkouška 0.1.0 na T460** (zip z Releases): co vidí ve výstupu vpravo, co chybí, jak rychlé to je. Neptat se na čísla.
- [ ] Tiché chyby, které hlasování nevidí, protože se oba motory spletou stejně (měření 2): velká/malá písmena v neproporcionálním
      písmu („obálky c4“), ztracený první znak buňky („výrazňovač“), × čtené jako x. Nápady: třetí hlas jen pro sporná slova
      (Tesseract ve dvou měřítkách, OnnxTR parseq), kontrola velkého písmena na začátku buňky/věty, výřez buňky s větším okrajem.
- [ ] Počet znaků z obrazu na vybledlém tisku přepočítává o ~12 % (přerušené tahy zleva doprava); teď ho drží jen „svědek“ (příznak
      jen když obrazu dá za pravdu jeden z motorů). Zkusit mez podle tloušťky tahu.
- [ ] Kopie kopie (černobílá, zrnitá) a 100 DPI: nejhorší třídy; zvážit odšumění (median 3×3) jen když je obraz zrnitý.
- [ ] Zvlněný list: zatím jen narovnání sklonu; rovnání po řádcích (dewarp) až podle měření.
- [ ] Kurzíva (sklon tahů) – zatím se nepozná; tučné ano (tloušťka tahu).
- [ ] Tabulky bez linek: hranice sloupců jen z mezer; sloučené buňky a víceřádkové buňky bez linek zatím ne.
- [ ] DOCX: dva sloupce článku jako oddíl Wordu se dvěma sloupci (teď text za sebou v pořadí čtení).
- [ ] Okno: kurzor do opravy přímo ve výstupu (teď dialog F2), Zpět/Znovu u oprav, výběr oblasti ke čtení, vícestránkové PDF
      s miniaturami v panelu Stránky.
- [ ] Čárové kódy a QR (OpenCV umí QR) jako objekt.
- [ ] Měření „na mém dokumentu“ pro Ondřeje (dokument s textem → vykreslit → přečíst → porovnat), jako PDF-boy „Vyzkoušet OCR“.

## Potom (E3–E5)

- [ ] Výkon na T460: cíl ≤ 10 s na stranu (sandbox 6–8 s na 2 jádrech).
- [ ] Napojení do PDF-boy (okno „Převod – pracovní kopie“ volá `OCRboy-cli prevod … --json`) – domluvit se se sešnou PDF-boy.
- [ ] Třetí motor podle měření (OnnxTR parseq multilingual, nebo OCR z Windows s českým balíčkem na Ondřejově stroji).
- [ ] Slovník: odfiltrovat tvary bez diakritiky ze slovníku Tesseractu (ovsem/ovšem), nebo frekvenční seznam ČNK (CC BY 4.0).

## Hotovo

- [x] E0 (2026-12-08): repo, zadání, research, plán; generátor a měření; jádro se dvěma motory, hlasováním a kontrolami; rozvržení;
      DOCX/XLSX/TXT/MD/JSON; příkazová řádka; okno se zdrojem a výstupem, ověřováním a exportem; sestavení pro Windows v CI.
