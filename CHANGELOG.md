# Změny

## 0.7.0 – formuláře s podtiskem a rukopisem, smlouva s PDF-boy, svědci v dokumentu (2026-12-11)

- **Ochranný podtisk** (D-033, `core/underprint.py`): barevné vlnovky dokladů (technický průkaz, osvědčení o emisích)
  se poznají podle odstínu rozprostřeného po celé ploše a už se neberou za razítko přes půl stránky, které spolklo řádky.
  Formuláře 100 dpi: tichá chybovost 17,11 → 14,30 %, jedna strana 36 → 8 %.
- **Rukopis jako nečitelný** (D-034, `core/hand.py`): slovo psané rukou (inkoust světlejší než tisk stránky, ne čisté
  slovo ze slovníku) je ke kontrole se stavem `rukou`, ne tichý šum. Formuláře → 14,04 %.
- **Smlouva s PDF-boy, verze 1** (D-035, `core/contract.py`, `core/geom.py`, `docs/SMLOUVA.md`): MODEL.json má rámečky slov
  v bodech stránky PDF (předúprava si zapisuje geometrii a obrací ji), stav slova, stopy „proč“, tabulky, značky
  a kontroly. `nastroj.json` pro sadu Boy\ vyrábí `build.py`.
- **Svědci v dokumentu** (D-036, `core/witness.py`): opakované slovo napříč stranami opraví nejisté písmeno (číslice jen
  označí a jen u kódů), rodné číslo potvrdí datum narození na téže straně (a naopak), VIN s I/O/Q se označí.
- **Kontext věty** (D-036, `core/context.py`): „měkkých části“ → návrh „částí“, jen označení, nikdy přepis.
- Skutečné dokumenty celkem 2,583 → 2,207 %, skeny 100 dpi 1,154 → 1,102 %, fotky 0,401 % beze změny; vymyšlené strany
  1,183 → 1,159 % (tichá čísla 17 → 12), označeno 8,1 → 8,9 %.

## 0.6.1 – čárka nad i v drobném písmu podle četnosti slov (2026-12-10, noc)

- **Čárka nad i** (D-032): ve skenech kolem 100 dpi se „í“ čte jako „i“ (čárka splyne s tečkou). Slovo, jehož varianta
  s prohozeným i/í je v češtině aspoň 10× častější, se opraví, aspoň 2× častější se označí. Větší písmo beze změny.
- Četnosti českých slov z wordfreq (data CC BY-SA 4.0) v `data/ces_freq_i.txt.gz`; sestavení `packaging/make_freq.py`.
- Skeny 100 dpi (text): tichá chybovost 1,249 → 1,154 %, dvojice popisek → hodnota 75 → 86 %; celá sada 20 skenů
  6,43 → 6,33 %; fotky a vymyšlené strany beze změny.

## 0.6.0 – část listu vzhůru nohama, políčka ve formulářích s drobným písmem (2026-12-10, noc)

- **Řádky vzhůru nohama** (D-031): přeložený list s částí textu otočenou o 180° se přečte i v otočené části, ve
  správném pořadí. Dřív z ní byl tichý šum.
- **Zaškrtávací políčka do 2,8× výšky písma**: formuláře s drobnými popisky a velkými políčky už nečtou políčka jako „[T]“.
- Nová skutečná sada 20 skenů v 100 dpi s pravdou z obrazu (OCR-testdata): znaky 80,8 → 85,2 %, tichá chybovost
  8,65 → 6,44 %; fotky, výplatní pásky a vymyšlené strany beze změny.

## 0.5.0 – fotky listů přes celý záběr, prohnuté řádky (2026-12-10, večer)

- **Narovnání listu s pojistkami** (D-030): list nalezený z okrajů podkladu se nebere, když by uřízl text nebo ho zkosil.
- **Prohnuté řádky** (`core/dewarp.py`): sklon řádků měnící se po stránce se srovná posunem sloupců obrazu.
- **Sklon rovnat vždy, když by dlouhé řádky splývaly** (stoupání přes šířku textu > 0,6 výšky písma).
- Skutečný 22stránkový dokument vyfocený mobilem (nová pravda v OCR-testdata): znaky 66,8 → 98,7 %, tichá chybovost 28,6 → 0,43 %.

## 0.4.0 – digitální PDF bez OCR, střídmá typografie (2026-12-10)

- **Digitální PDF se čte z textové vrstvy** (D-026): přesný text, velikost, tučné a linky z PDF za setiny sekundy, bez
  chyb čtení a bez nesmyslů z obrázků ke kontrole. Skeny s neviditelnou vrstvou od skenovací aplikace se čtou dál OCR.
- **Střídmá typografie** (D-027): na obrazovce nejvýš 3 velikosti na stránku, menšina řady dostane velikost řady, tučné
  proti sousedním řádkům. Word: jedna velikost textu, tučné jen celé řádky, čísla vpravo po sloupcích, čeština.
- **Formulář bez linek podle zdroje** (D-028): Word řádky s tabulátory na místech sloupců, Excel a kopírovaný text řady
  a sloupce podle polohy ve zdroji (místo tabulky, která slévala popisky různých řad).
- **Nula proti o/O** (D-029): v čísle rozhodne 0; skutečné dokumenty označeno 10,9 → 8,1 %, tichá chybovost beze změny.
- Okno: po otevření souboru zmizí stránky předchozího a ukáže se „Načítám…“; strana z PDF má místo shody „text z PDF“;
  vybraná záložka už není tučná (ořezávala se „Nápověda“).

## 0.3.1 – tiché chyby v číslech (2026-12-09, večer)

- **Číslice bez čtení písmen** (D-025): nula přečtená oběma motory jako písmeno „o“ v poli hodnoty, desetinná čárka
  přečtená jako tečka (rozhoduje tvar v obraze), osamocená písmena ze zbytků linek – vše se opraví nebo označí ke kontrole.
- Buňka, kterou přečetl jen druhý motor, se už neztratí (ukáže se ke kontrole); slovník nerozhoduje neshodu písmeno/číslice.
- Skutečné dokumenty: tichá chybovost plný 0,81 → **0,24 %**, rychlý 0,91 → 0,45 %; čísla 91 → 94 %.
  Vymyšlené strany: plný 1,50 → 1,19 %, rychlý 2,07 → 1,91 %.

## 0.3.0 – rychlý profil a měření na skutečných dokumentech (2026-12-09)

- **Rychlý profil** (D-022, `--profil rychly`): oba motory s levnějším nastavením (Tesseract tessdata_fast, menší stránka
  a detekce jen v obdélníku s inkoustem, značky v polovičním rozlišení, otočení jen při nízké shodě motorů). Na skutečných
  dokumentech 1,97× rychlejší (6,1 → 3,1 s na stranu) při znacích 98,0 %, slovech 94,0 % a číslech 89,5 % (plný 98,1 / 94,2
  / 91,4 %). Pro vložení do dalších nástrojů: `OCRboy-cli prevod soubor --profil rychly --json`.
- **Tesseract bez alternativ LSTM** (D-024): na skutečných dokumentech tichá chybovost 0,98 → 0,81 %, čísla 88 → 91 %.
- **Měření na skutečných dokumentech** (`tests/bench_real.py`, D-023): ručně ověřená pravda 6 výplatních pásek v soukromém
  repu, souhrn bez názvů v `docs/MERENI_SKUTECNE.md`; `tests/bench.py --profil rychly` → `docs/MERENI_RYCHLY.md`.

## 0.2.1 – přehrání skutečnou rychlostí (2026-12-09)

- F6 přehraje průchod skutečnou rychlostí (1×), Shift+F6 zpomaleně (0,35×, `ui.replay_slow`) – volba Ondřeje 3c.

## 0.2.0 – výstup jako zdroj, průchod naživo, kontrolní součty (2026-12-09)

- **Výstup vpravo** se sází po řádcích: jedno písmo, společné účaří, pár velikostí na stránku z výšky malých písmen,
  šíře písma dokumentu jedním měřítkem, jemné přizpůsobení úseku (±7 %), slova na místech ze zdroje, kotvená k vodítkům
  zarovnání; tučné po řádcích z tloušťky tahu; linky tak, jak jsou v obraze (`core/typo.py`, `ui/typeset.py`).
- **Okno:** název souboru nahoře vpravo, karta s točícím se kolečkem hned po otevření, **průchod naživo** (původní fotka
  s nalezeným listem, narovnání, mapa „kam padne zrak“, rámečky řádků, červený čtecí rámeček Tesseractu, modré dávky
  PP-OCR, text obou motorů ve výstupu, hlasování, kontroly, vodítka) a **přehrání průchodu** zpomaleně (F6).
- **Lupa** na stejném místě vlevo i vpravo (Ctrl+L, Shift+kolečko), **pravítka** v mm, **mřížka**, **vodítka** (zarovnání,
  účaří, bloky, kontroly, nitkový kříž), **Čisté**.
- **Kontrolní součty a číslice:** součty ve sloupcích tabulek, IČO, rodné číslo, číslo účtu (kódy bank ČNB), IBAN, platná
  data a časy; počty znaků po řadách zrcadlově (vlevo odhad z obrazu, vpravo výstup, zeleně = shoda).
- Opravy: namodralý černý text skenu se bral jako razítko a mazal se z obrazu pro čtení; řádky v buňkách tabulky měly počet
  znaků z obrazu 0; datum „20. 4. 2025“ ztrácelo mezery; obří zvětšení stránky s drobným písmem (122 Mpx) má strop 40 Mpx;
  velký obraz stránky se v okně nezobrazil (limit Qt 256 MB).
- Měření (40 vymyšlených stran): znaky 97,51 → 97,61 %, tichá chybovost 1,64 → 1,53 %, formuláře 1,61 → 0,82 %,
  fotky 0,94 → 0,41 %.

## 0.1.0 – rozpracováno (2026-12-08)

- Repo, zadání, research, plán (`docs/`).
- Generátor vymyšlených stránek se známou pravdou (6 druhů × 4 písma × 10 poškození) a měření (`tests/bench.py`).
- Jádro: načtení PDF a obrázků, předúprava (fotka, otočení, světlo, zvětšení, sklon se zkouškou čtení), barevná razítka a podpisy,
  linky, detekce řádků PP-OCRv5, dva motory (Tesseract 5.5 best, PP-OCRv5 latin), hlasování po znacích se slovníkem, kontrola počtu
  znaků na řádku, rozvržení (tabulky s linkami i bez, sloupce, odstavce).
