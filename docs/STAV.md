# Stav a předávka

Poslední sešna: **2026-12-09 → 2026-12-11** (0.2.1 → 0.6.1: skutečné sady, dva profily, fotky, skeny 100 dpi, í/i).
Mapa sešny: `docs/PREDAVKA_2026-12-11.md`. Další sešna začne oddílem **„Kde začít příště“** dole (bod 00), pak `TODO.md`.

## Verze 0.7.0 – formuláře, dokument jako celek, smlouva pro PDF-boy (2026-12-11)

- **2a (D-033):** zelený ochranný podtisk (vlnovky) poznán podle pásma odstínu, pokrytí a rozprostření (`core/underprint.py`);
  nebere se jako razítko, takže razítkové „značky“ už nepolykají řádky textu. Rukopis ve formulářích (`core/hand.py`): slovo
  s inkoustem výrazně světlejším/jiným než tisk strany a mimo slovník → druh `rukou`, znaky nejisté („rukopis?“), ne tichý šum.
  Formuláře 100 dpi: tichá **17,109 → 14,039 %**. Zamítnuto: zesvětlení podtisku (zisk 3 i 1,5 horší), filtr pásu textu podle linek.
- **A (D-034):** `core/witness.py` – stejné slovo na více stranách hlasuje (jen písmena v kořeni, číslice v kódech jen označí,
  jisté čtení se nemění); VIN (I/O/Q označit), RČ proti datu narození na téže straně. `bench_real.py` hlasuje po dokumentech.
- **B (D-035):** model JSON `"smlouva": 1` (`core/contract.py`, `docs/SMLOUVA.md`): slova s rámečky v bodech stránky zdroje
  (zpětný řetěz předúpravy `core/geom.py`: perspektiva, měřítko, otočení, prohnutí), stav, jistota, stopy „proč“; `nastroj.json`
  v `dist/OCRboy/` (`tool.py`).
- **C (D-036):** `core/context.py` – pád podle souseda („…ých/…ích“ + slovo na -i → návrh -í, označit, nepřepsat).
- Měření (48 skutečných stran, plný): celkem tichá **2,583 → 2,207 %**, foto 0,401 % beze změny, sken100 1,154 → 1,102 %.
  Vymyšlené (`tests/bench.py`): 1,183 → 1,159 %, tichá čísla 17 → 12, ale označeno 8,1 → 8,9 % (cena, TODO).

## Verze 0.6.1 – čárka nad i podle četnosti slov (2026-12-10, noc)

- `core/accents.py` (D-032): v drobném písmu (zdroj < 10,5 bodu) se í/i rozhoduje četností slov (wordfreq, CC BY-SA 4.0).
  Skeny 100 dpi (text): tichá 1,249 → 1,154 %; zbývá pád slova (dětí/děti), který potřebuje kontext věty.
- Ondřejova vize (2026-12-10 23:08, deník): nástroje po oblastech, zvlášť rychlé a zvlášť přesné, spolupracují; OCR
  jako detektivka z nezávislých stop (četnost, téma, kontext, souvislosti v dokumentu, soukromý kontext případu).

## Verze 0.6.0 – část listu vzhůru nohama, políčka v drobném formuláři (2026-12-10, noc)

- Nová skutečná sada: 20 skenů v 100 dpi (2 v 200 dpi), text i formuláře s ochranným podtiskem, razítky a rukopisem;
  pravda z obrazu v OCR-testdata (druhy `sken100`, `sken100-formular`, `sken200`). Rukopis se nepočítá.
- `core/flip.py` (D-031): nejistý řádek se zkusí otočený o 180°; od 3 takových se celá oblast přečte otočená a otočí
  kolem středu. Strana s polovinou vzhůru nohama: znaky 22 → 64 %.
- `core/checks.py`: zaškrtávací políčko až 2,8× výšky písma (formulář s drobnými popisky: 0 → 58 políček).
- Zamítnuto: čárka nad i doplněná ze slovníku (slovník z Tesseractu na to nestačí, D-031).
- Měření: viz `docs/MERENI_SKUTECNE.md`; vymyšlené strany beze změny (1,183 %).

## Verze 0.5.0 – fotky listů přes celý záběr (2026-12-10, večer)

Ondřej poslal 22 fotek vícestránkového dokumentu. Pravdu přepsaly nezávisle sešna PDF-boy i OCR-boy; oba přepisy se shodují
na slovo (jediný rozdíl: useknuté záhlaví jedné strany, v obou `# nejisté`). Uloženo v soukromém OCR-testdata.

- Narovnání listu s pojistkami (text mimo list, zkosení řádků), narovnání prohnutých řádků (`core/dewarp.py`),
  sklon rovnat vždy, když dlouhé řádky splývají (D-030).
- Těch 22 stran (plný profil): znaky **66,8 → 98,7 %**, tichá chybovost **28,6 → 0,43 %**. Zbytek: kurzíva (2 strany),
  rozmazané strany, slovenské „ô“ (Tesseract ces ho nemá), m², ½, slovníková diakritika (-i čtené jako -í).
- Skutečné dokumenty celkem (28 stran): `docs/MERENI_SKUTECNE.md`.

## Verze 0.4.0 – po Ondřejově kritice (2026-12-10, v noci)

Kritika (screenshoty, hlasovka 19 min, 2026-12-10 01:32): UI se líbí, ale OCR „na velice špatné úrovni“ – na digitálním
PDF (není to sken) spousta chyb, „Ke kontrole“ jako captcha, v řádku míchaná písma, velikosti a tučné, Word působí
amatérsky, nula čtená jako M, po otevření nového souboru zůstaly stránky starého.

- **Digitální PDF z textové vrstvy** (D-026): přesný text a písmo bez OCR; skeny s neviditelnou vrstvou dál OCR.
- **Střídmá typografie** (D-027) na obrazovce i ve Wordu; **formuláře podle polohy ve zdroji** (D-028) ve Wordu
  (tabulátory), v Excelu a v kopírovaném textu.
- **Nula proti o/O** (D-029): skutečné dokumenty (plný) označeno 10,9 → 8,1 %, tichá chybovost 0,240 % beze změny.
- Okno: „Načítám…“ místo stránek starého souboru, „text z PDF“ u digitální strany, záložka „Nápověda“ se neořezává.

| Profil (0.4.0) | skutečné dokumenty (6 stran) | vymyšlené strany (40) |
|---|---|---|
| plný | tichá **0,240 %**, označeno 8,1 %, čísla 93,8 %, Word dvojice 88,3 % | tichá 1,192 %, beze změny |
| rychlý | tichá 0,446 %, označeno 11,3 %, čísla 90,1 % | beze změny (nespouštěno znovu: změny rychlý profil netýkají) |

## Verze 0.3.0 – co přibylo (2026-12-09, odpoledne)

- **Dvě varianty jednoho jádra** (D-022, Ondřejovo zadání v `docs/ZADANI.md`): profil `plny` (oba motory na každém řádku,
  zkoušky čtením, průchod naživo) a `rychly` (tessdata_fast, menší stránka, detekce jen v obdélníku s inkoustem, OSD jen při
  nízké shodě motorů). CLI `--profil rychly`; okno zatím vždy plné.
- **Měření na skutečných dokumentech** (`tests/bench_real.py`, D-023): pravda 6 výplatních pásek (3 skeny, 3 fotky)
  v soukromém `OCR-testdata/pravda/*.grid`, ověřená součty a anglickými verzemi od Ondřeje (`reference_en/`).
- **Tesseract bez alternativ LSTM** (D-024): lepší čtení na skutečných dokumentech i vymyšlených stranách.

| Profil (0.3.1) | skutečné dokumenty (6 stran) | vymyšlené strany (40) |
|---|---|---|
| plný | tichá chybovost **0,24 %**, znaky 98,49 %, čísla 93,8 %, 5,8 s/str | tichá 1,19 %, znaky 97,95 %, čísla 94,2 %, 5,3 s/str |
| rychlý | tichá 0,45 %, znaky 98,35 %, čísla 90,1 %, 2,8 s/str (2,1×) | tichá 1,91 %, znaky 97,09 %, 2,8 s/str (1,9×) |

0.3.1 (D-025): číslice bez čtení písmen (`core/digits.py`) – nula jako „o“, čárka jako tečka podle tvaru, osamocená
písmena; buňka přečtená jen PP-OCR se neztratí; slovník nerozhoduje neshodu písmeno/číslice. Ondřejova volba
2026-12-09: rychlý profil držet ~2× při kvalitě plného (3× za cenu horších čísel ne).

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

00. **Po 0.7.0 (2a, A, B, C hotové v první podobě)** – další kroky podle přínosu:
    - Formuláře 100 dpi stále 14 % tiché: nejhorší je vybledlá rozmazaná strana (polovina tichých chyb = chybějící slova);
      výška písma (`vyska_tahu`) se na rozmazaném 100 dpi podhodnocuje → zvětšení nestačí. Razítka do oblouku zatím jen jako
      značky (bez zvláštního tvaru).
    - Svědci: laboratorní vztahy (MCV = HCT/RBC, MCH, MCHC, RATIO), šablona úředního formuláře (nápad PDF-boy), SPZ.
    - Označeno na vymyšlených 8,9 % (z 8,1): rozebrat, co přidal rukopis/svědci, a ubrat falešné poplachy.
    - PDF-boy: adaptér na smlouvu 1 je na straně PDF-boy (`docs/SMLOUVA.md`), domluvit přes jeho sešnu.
0. **Ondřejova kritika 2026-12-10** (`docs/DECISIONS.md` D-026–D-029): zeptat se, jak působí 0.4.0 na jeho souborech
   (digitální PDF, Word z výplatní pásky). Otevřené z kritiky: (a) rastrové obrázky uvnitř digitální strany se nečtou;
   (b) „Ke kontrole“ ukazuje výřezy i z šumu (razítko, okraj) – zvážit skrytí jednopísmenných nesmyslů; (c) nápověda
   „hned po ruce“ (přehlédl ji) a srozumitelnost panelu vlevo; (d) zdvojené znaky („66“, „ó6“) jsou znak jen
   z Tesseractu – označené, ne tiché; (e) samotné „|“ ze zbytku linky vyřadit z rámečku řádku před rozvržením (D-029).
1. **Zbylé tiché chyby na skutečných dokumentech** (plný 0,24 %; rozbor soukromě `bench_real.py --show`): háčky a čárky
   (í/ý bez čárky: „čislo“, „Přijmy“, „Použity“ – oba motory shodně), tečka za zkratkou („Prac.“, „hod.“, „Ost.“ bez
   tečky), vypadlá hodnota s jednotkou na rozmazaném skenu. Nápady: počet háčků a čárek z obrazu proti textu (kontrola bez
   čtení písmen, TODO), tečka za zkratkou podle malého kusu inkoustu za slovem.
2. Vymyšlené strany (1,19 %): laboratoř (6,6 %), kopie kopie (2,3 %), zvlnění (1,9 %), vybledlé (1,8 %).
3. Pravda pro notářský zápis str. 1 (španělsky, přepsat z obrazu; anglický překlad pravdou být nemůže).
4. Přepínač profilu v okně (zatím jen `--profil` v příkazové řádce); dojmy z T460 (Ondřej pošle později).
5. Napojení do PDF-boy až po splnění 0,1 % (volba 4a z 2026-12-08); rychlý profil je připravený (`--profil rychly --json`).
