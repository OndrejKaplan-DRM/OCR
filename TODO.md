# TODO

Seřazeno podle přínosu. Plán a etapy: `docs/PLAN.md`. Čísla: `docs/MERENI.md`.

## Teď (E0 → E1)

- [ ] **2a (Ondřej 2026-12-10):** rukopis ve formulářích označit jako nečitelný místo tichého šumu; ochranný podtisk
      (vlnovky) odfiltrovat; razítka do oblouku nečíst.
- [ ] **Dokument jako celek:** stejná entita na více stranách hlasuje (jméno, RČ, VIN, SPZ), dva skeny téže strany hlasují.
- [ ] **Svědci čísel:** RČ bez lomítka (mod 11), VIN, laboratorní vztahy (MCV = HCT/RBC, MCH, MCHC, PCT, RATIO).
- [ ] **Kontext věty:** pád podle sousedního slova (měkkých částí → í), dvojice slov.
- [ ] **Spis stránky** (kandidáti + stopy „proč“) jako společný formát pro OCR-boy, PDF-boy a okno; rychlé a přesné nástroje
      po oblastech (vize Ondřeje 2026-12-10).
- [ ] Porovnat pravdu sady 2026-12-10 (20 skenů) s pravdou sešny PDF-boy, až ji uloží.
- [ ] **Po kritice 2026-12-10** (0.4.0 hotovo: textová vrstva, střídmá typografie, formuláře podle zdroje, 0/o):
      ověřit s Ondřejem na jeho souborech; rastrové obrázky v digitální straně (číst, nebo jen ukázat?); „Ke kontrole“
      bez šumu z razítek a okrajů; nápověda hned po ruce a srozumitelnější panel vlevo; „|“ ze zbytku linky vyřadit
      z rámečku řádku před rozvržením (D-029, zamítnutá varianta po slovech); viditelná, ale nesmyslná vrstva PDF
      (latinský šum) poznat slovníkem nebo vzorkem OCR (D-026).
- [ ] **Zbylé tiché chyby skutečných dokumentů** (plný 0,24 %): í/ý bez čárky (oba motory shodně), tečka za zkratkou,
      vypadlá hodnota s jednotkou na rozmazaném skenu. Kontrola háčků a čárek z obrazu (viz níže).
- [ ] Okno: přepínač profilu plný/rychlý (zatím jen CLI `--profil`). Rychlý profil držet ~2× (Ondřej 2026-12-09).
- [ ] Pravda pro notářský zápis str. 1 (španělsky; anglický překlad od Ondřeje pravdou být nemůže).
- [ ] Ondřejovy dojmy z T460 (pošle později): výstup proti zdroji, srozumitelnost průchodu.
- [ ] Notářská výplň „- - - -“ za textem: rozpoznat jako přerušovanou linku a ve výstupu ji kreslit (teď se ztrácí).
- [ ] Zvýrazňovač: poznat žlutou plochu pod slovem a ve výstupu ji ukázat jako zvýraznění (teď se jen nebere jako razítko).
- [ ] Sazba: patkové písmo zdroje poznat (patky na tazích) a kreslit patkovým; kurzíva; číslo vpravo zarovnané v buňce, když
      sloupec nemá ≥ 3 řádky pro vodítko.
- [ ] Kontrolní součty: rozdíl (10 000 − 1 175 = 8 825), DPH (21 % ze základu), součin (hodiny × sazba); řádek „Celkem“, který
      nesedí, označit. Diakritika: počet háčků a čárek z obrazu proti textu (další kontrola bez čtení písmen).
- [ ] Průchod naživo: krokování po událostech (F6 = 1×, Shift+F6 = 0,35× hotovo).
- [ ] Sazba: notář strana 2 má 10 drobných překryvů slov (hustý odstavec, čárky a pomlčky); řádky dvou sloupců, které rozvržení slilo do jednoho, kreslit po kusech (teď jen vlastní účaří slova).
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

- [x] 0.3.1 (2026-12-09): číslice bez čtení písmen (D-025), tichá chybovost skutečných dokumentů 0,81 → 0,24 %.
- [x] 0.3.0 (2026-12-09): rychlý profil 2× (D-022), Tesseract bez alternativ (D-024).
- [x] 2026-12-09: pravda 6 výplatních pásek (`OCR-testdata/pravda/*.grid`, ověřená součty a anglickými verzemi),
      `tests/bench_real.py`, měření 1 na skutečných dokumentech (`docs/MERENI_SKUTECNE.md`).
- [x] 0.2.0 (2026-12-09): výstup sázený jako zdroj, průchod naživo a přehrání, lupa/pravítka/mřížka/vodítka, kontrolní součty,
      opravy razítek a mezer v datu; soukromé repo se zkušebními dokumenty.
- [x] E0 (2026-12-08): repo, zadání, research, plán; generátor a měření; jádro se dvěma motory, hlasováním a kontrolami; rozvržení;
      DOCX/XLSX/TXT/MD/JSON; příkazová řádka; okno se zdrojem a výstupem, ověřováním a exportem; sestavení pro Windows v CI.
