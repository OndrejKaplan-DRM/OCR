# Stav a předávka

Poslední sešna: **2026-12-08/09 noc** (druhá: výstup jako zdroj, průchod naživo, lupa a vodítka, kontrolní součty).
Další sešna začne oddílem **„Kde začít příště“** dole, pak `TODO.md`.

## Verze 0.3.0 – co přibylo (2026-12-09, odpoledne)

- **Dvě varianty jednoho jádra** (D-022, Ondřejovo zadání v `docs/ZADANI.md`): profil `plny` (oba motory na každém řádku,
  zkoušky čtením, průchod naživo) a `rychly` (tessdata_fast, menší stránka, detekce jen v obdélníku s inkoustem, OSD jen při
  nízké shodě motorů). CLI `--profil rychly`; okno zatím vždy plné.
- **Měření na skutečných dokumentech** (`tests/bench_real.py`, D-023): pravda 6 výplatních pásek (3 skeny, 3 fotky)
  v soukromém `OCR-testdata/pravda/*.grid`, ověřená součty a anglickými verzemi od Ondřeje (`reference_en/`).
- **Tesseract bez alternativ LSTM** (D-024): lepší čtení na skutečných dokumentech i vymyšlených stranách.

| Profil | skutečné dokumenty (6 stran) | vymyšlené strany (40) |
|---|---|---|
| plný | tichá chybovost 0,81 %, znaky 98,05 %, čísla 91,4 %, 6,1 s/str | tichá 1,50 %, znaky 97,63 %, 6,2 s/str |
| rychlý | tichá 0,91 %, znaky 98,03 %, čísla 89,5 %, 3,1 s/str (1,97×) | tichá 2,07 %, znaky 97,07 %, 3,2 s/str (1,94×) |

Cíl Ondřeje „aspoň 3× rychlejší“ zatím nesplněn: podlahou je rozpoznávač PP-OCR (~1,5 s na stranu na 2 jádrech);
varianta 3,3 s/str s Tesseractem jako jediným motorem měla tichou chybovost 1,83 % a čísla 83 % (D-022 doplněk).

## Verze 0.2.0 – co přibylo (2026-12-09)

- **Výstup vpravo jako zdroj** (D-015): `core/typo.py` měří ze spojitých tahů účaří, výšku malých písmen, třídy velikostí
  stránky, tučné po řádcích a vodítka zarovnání; `ui/typeset.py` sází jedním písmem na společné účaří, šíře písma stránky
  jedním měřítkem, úsek ±7 %; linky z obrazu. Snímky obou ploch bez okna: `python tests/snap.py SOUBOR --slozka OUT`.
- **Průchod naživo a přehrání** (D-018): karta s kolečkem a jménem souboru, původní fotka s nalezeným listem, mapa detektoru,
  rámečky řádků, červený čtecí rámeček Tesseractu, modré dávky PP-OCR, text obou motorů vpravo, hlasování, kontroly, vodítka;
  F6 přehraje průchod skutečnou rychlostí, Shift+F6 zpomaleně (0,35×) – D-021.
- **Lupa, pravítka, mřížka, vodítka, Čisté** zrcadlově na obou plochách (D-019).
- **Kontrolní součty a číslice** (D-017): součty ve sloupcích, IČO, rodné číslo, účet, IBAN, data; panel Informace je vypíše,
  vodítka je orámují zeleně / červeně; počty znaků po řadách zrcadlově (vlevo z obrazu, vpravo výstup).
- **Opravy rozpoznávání:** namodralý černý text už není razítko (D-016), datum „20. 4. 2025“ drží mezery (D-020), strop
  zvětšení 40 Mpx, počet znaků z obrazu i v buňkách tabulek.
- **Soukromé zkušební dokumenty:** repo `OndrejKaplan-DRM/OCR-testdata` (soukromé, ověřeno), 7 PDF / 13 stran v `dokumenty/`,
  pravda zatím nepřepsaná (`pravda/`). Pravidla v jeho CLAUDE.md: nic odtud do veřejného repa, paměti ani chatu.

## Verze 0.1.0 (E0) – základ

- **Plán a research:** `docs/PLAN.md` (cíl, definice 99,9 %, konzilium, 5Why, mentální modely, Pareto, 48 use casů, FAQ, ELI20, etapy),
  `docs/RESEARCH.md` (motory, hlasování, Apple/ABBYY/Windows/Chrome, stížnosti uživatelů, zdroje).
- **Jádro** (`src/ocrboy/core/`, bez Qt): PDF i obrázky (obrázek z PDF s maticí umístění), fotka → list a perspektiva (z PDF-boy),
  otočení 90/180/270° a sklon se **zkouškou čtením**, měřítko písma bez teček šumu, barevná razítka a podpisy jako obrázky,
  linky tabulek, zaškrtávací políčka ☐/☒, detekce řádků PP-OCRv5, **dva motory** (Tesseract 5.5 best ces + PP-OCRv5 latin)
  na stejném výřezu, **hlasování po znacích** (zarovnání, váhy po třídách znaků, naučené dvojice, slovník), číslice nikdy potichu,
  **kontrola počtu znaků na řádku z obrazu** (se svědkem), tučné z tloušťky tahu, velikost písma z výšky malých písmen.
- **Rozvržení:** tabulky s linkami (mřížka, sloučené buňky) i bez linek (mezery), dva sloupce článku, odstavce bez tvrdých zalomení
  s dělením slov, nadpisy, adresní bloky se zalomením, zarovnání, odsazení.
- **Výstupy:** DOCX (skutečné tabulky Wordu, odstavce, razítka/podpisy jako obrázky, nejistá slova žlutě), XLSX (čísla jako čísla,
  nuly na začátku a vzorce jako text, sloučené buňky), TXT, Markdown, JSON (schéma 1).
- **Příkazová řádka:** `OCRboy-cli prevod soubor [--docx --xlsx --txt --md --json]`, `stav`; `--proces` pro okno (a PDF-boy).
- **Okno** (PySide6, vzhled PDF-boy): nahoře záložky Domů/Ověřit/Export/Zobrazení/Nápověda, vlevo úzký pruh ikon (Ke kontrole,
  Stránky, Struktura, Informace), uprostřed **zdroj | výstup** se společným posunem a zoomem, slovo pod myší zvýrazněné na obou
  stranách, počty znaků u řádků, Tab = další nejisté, Enter = potvrdit, F2 = opravit, Ctrl+W/Ctrl+E = Word/Excel.
  Start okna 0,9 s bez jádra (test hlídá), rozpoznávání běží jako proces.
- **Sestavení pro Windows** v CI (`.github/workflows/build.yml`): zip v Releases (`prubezne`), zkouška sestavené aplikace.

## Co bylo ověřeno a kde

| Co | Linux (sandbox) | Windows (GitHub Actions) | Ondřejův T460 |
|---|---|---|---|
| Testy (29: jádro, výstupy, okno, celý běh přes proces) | ✔ | ✔ 28 + 1 opraven po běhu (písmo v testu) – běh 48163044255 | — |
| Sestavená aplikace: jádro přečetlo 37/37 slov zkušební stránky, DOCX/XLSX/TXT/JSON, okno přes proces OCRboy-cli | — | ✔ selftest, snímek okna ve větvi `ci-results` | **neověřeno** |
| Příkazová řádka na fotce faktury z generátoru | ✔ | ✔ 3,9 s, 3 slova ke kontrole | — |
| Měření na 40 vymyšlených stranách | ✔ `docs/MERENI.md` | — | — |
| Ondřejovy skutečné dokumenty (7 PDF, 13 stran) | ✔ přečteny, tabulky nalezeny, fotky narovnány, 5–10 s na stranu; **přesnost nezměřena** (pravda nepřepsána) | — | — |

Velikost: zip 186 MB, složka 384 MB (OpenCV 86 MB, ICU z tesserocr 33 MB, ONNX Runtime 37 MB, MuPDF 39 MB) – k zeštíhlení.

## Naměřeno (vymyšlené stránky, `docs/MERENI.md`)

Měření 1 → 3: znaky 91,6 → 97,5 %, **tichá chybovost 7,4 → 1,6 %** (cíl ≤ 0,1 % **zatím nesplněn**), označeno slov 6,9 %.
Nejlepší: tabulky bez linek a články (~0,4 % tichých chyb, znaky 99,2–99,7 %); čisté skeny dopisů a faktur 99,9–100 %.
Nejhorší: laboratorní výsledky (µ, rozsahy, šipky ↑↓, krátké buňky), kopie kopie, zvlněný list (láme mřížku tabulky).
Rychlost: 5–9 s na stranu v sandboxu (2 jádra), 3–4 s na serveru CI.

## Známé slabiny

- Oba motory se občas spletou stejně (velká/malá písmena v neproporcionálním písmu, × jako x, ztracené „↑“) – tichá chyba.
- Zvlněný list a hřbet knihy: jen sklon, žádné rovnání řádků.
- Kurzíva se nepozná; písma se nerozlišují (výstup Calibri/Segoe UI).
- Šipky ↑↓ a hvězdičky v laboratorních tabulkách se nečtou.
- Počet znaků z obrazu na vybledlém tisku přepočítává (~12 %); příznak drží jen „svědek“.
- Velikost sestavení 384 MB.

## Kde začít příště

1. **Tiché chyby ze skutečných dokumentů** (`docs/MERENI_SKUTECNE.md`; rozbor soukromě `bench_real.py --show`), podle
   četnosti: nula čtená jako písmeno „o“ v číselném sloupci skenu (oba motory shodně), desetinná čárka jako tečka na fotce
   („X,Y d“), vypadlá hodnota v buňce skenu (nepřečtený inkoust je jen příznak stránky, ne místa), í/ý bez čárky
   v PP-only čtení, rozmazaný sken. Po každé opravě `bench_real.py` (oba profily) + `bench.py`.
2. **Rychlý profil k 3×** jen když Ondřej zvolí (viz poslední odpověď v chatu / volby v `docs/DECISIONS.md` D-022 doplněk):
   jinak držet 2× při kvalitě plného. Nápady: PP-OCR jen na sporné řádky při spolehlivější jistotě Tesseractu (kalibrace
   jistoty na pravdě), dvě vlákna Tesseractu fast.
3. Pravda pro notářský zápis str. 1 (španělsky, přepsat z obrazu; anglický překlad pravdou být nemůže).
4. Dojmy z T460 (Ondřej pošle později): výstup proti zdroji, srozumitelnost průchodu, rychlost obou profilů.
5. Napojení do PDF-boy až po splnění 0,1 % (volba 4a z 2026-12-08); rychlý profil je pro to připravený (`--profil rychly --json`).
