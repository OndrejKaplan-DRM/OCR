# Rozhodnutí

Formát: D-číslo, datum, rozhodnutí, proč, alternativy. Průběh a slepé uličky: `.std/journal.jsonl` (výtah `.std/digest.md`).

- **D-001 (2026-12-08) Stack:** Python 3.12 + PySide6 6.12 + PyMuPDF 1.28.2 + OpenCV + tesserocr 2.13 + onnxruntime. Stejný základ jako
  PDF-boy a PicsViewer (PyInstaller onedir, CI na Windows). tesserocr má wheel `win_amd64` s přibaleným Tesseractem 5.5.4 a dává znaky
  s polohou, jistotou a alternativami. Alternativy: pytesseract (exe, jen TSV), MuPDF pdfocr (bez jistoty slov).
- **D-002 Dva nezávislé motory:** A = Tesseract 5.5 LSTM `tessdata_best` ces (slovník), B = PP-OCRv5 latin mobile (ONNX, CTC bez slovníku),
  detekce řádků PP-OCRv5 mobile det. Chyby leží jinde (ověřeno: A kazí °, ±, §, Ú; B kazí ď, ť, mezery). Třetí hlas (OnnxTR, OCR
  z Windows) až podle měření.
- **D-003 Cíl 99,9 % = tichá chybovost ≤ 0,1 %** (neoznačené chyby / všechny znaky), vedle automatické přesnosti a míry označení ≤ 5 %.
- **D-004 Jádro bez Qt, příkazová řádka s `--json` a verzí schématu**; okno pouští jádro jako proces (jako PDF-boy své OCR).
- **D-005 Modely mimo git** (`packaging/get_models.py`, otisky SHA-256); slovník češtiny vytažený z `ces.traineddata` je v repu
  (`src/ocrboy/data/ces_words.txt.gz`, 0,9 MB) – tesserocr nemá IsValidWord a nástroje na vytažení nejsou ve Windows.
- **D-006 Oba motory čtou týž výřez řádku z detektoru** (PP těsný, Tesseract s bílým okrajem 10 px): zarovnání je pak po znacích
  v jednom řádku, ne po stránce. Detektor najde i osamocené „0“ ve formulářích, které Tesseract psm 4/11 ztrácí.
- **D-007 Hlasování:** shoda = OK; neshoda = vážené důkazy (váhy po třídách znaků) + naučené dvojice neshod (≥ 12× a ≥ 97 % → rozhodnuto)
  + slovník (právě jedna varianta platná). Číslice se nikdy nerozhodují potichu. Znak, který viděl jen motor B, se nevkládá, ale soused
  se označí.
- **D-008 Razítko přes text:** barevný inkoust se z obrazu pro čtení vyjme (černý tisk pod ním zůstane), linky se hledají až potom
  a uvnitř razítka se nepočítají (oblouk razítka vypadal jako vodorovná linka).
- **D-009 Otočení o 90/180/270° jen po zkoušce čtením** (pás ~6 řádků oříznutý v mezerách, Tesseract psm 6, jistota × podíl slov
  ze slovníku): OSD se na vybledlé stránce spletlo o 180° s jistotou nad prahem.
- **D-010 Sklon ≥ 1° se rovná vždy, 0,15–1° jen když zkouška čtením nezhorší** (zadání: „pokud by to nevedlo k horšímu rozpoznání“).
  Zkouška na pásu řezaném přes řádky zamítla správné narovnání 6° (slepá ulička v deníku).
- **D-011 Počet znaků z obrazu označí řádek jen se „svědkem“:** když obrazu dá za pravdu aspoň jeden z motorů. Samotný odhad se na
  fotkách mýlí o 5–20 %, na zrnité kopii nesmyslně (pak se nekontroluje vůbec, −1).
- **D-012 Neproporcionální písmo a čísla:** mezeru za desetinnou čárkou mezi číslicemi, kterou vidí jen jeden motor, nevkládat;
  mezera mezi číslicemi (tisíce) jen při jasné mezeře v obraze, jinak číslice označit. Čárku mezi číslicemi, kterou vidí jen PP,
  vložit a označit.
- **D-013 Naučené dvojice neshod** (`data/pairs.json`, `tests/bench.py --kalibrace`): učí se na písmech DejaVu a Liberation Mono,
  měří na Liberation Sans a Serif. 247 dvojic, rozhoduje 17 (≥ 12× a ≥ 97 %), např. `*|°` → °, `+|±` → ±, `8|§` → §, `x|×` → ×.
- **D-014 Okno:** nahoře záložky (Domů, Ověřit, Export, Zobrazení, Nápověda) s jednou řadou tlačítek s popisky; vlevo úzký pruh
  ikon (Ke kontrole, Stránky, Struktura, Informace); uprostřed zdroj | výstup se společným posunem a zoomem, slovo pod myší zvýrazněné
  na obou stranách; plocha výstupu lehce šedá („pracovní kopie“, jak chtěl Ondřej u PDF-boy). Tab/Enter/F2 jako ABBYY Ověření.
- **D-015 Výstup se sází po řádcích z měření obrazu, ne ze slov motorů** (2026-12-08, Ondřej: „ta pravá strana vypadá
  otřesně“). Jádro (`core/typo.py`) změří ze spojitých tahů účaří a výšku malých písmen řádku, shlukne výšky do tříd
  velikostí stránky (±10 %, malá skupina třídu netvoří, nejisté měření → převládající třída) a najde svislá vodítka
  zarovnání. Okno (`ui/typeset.py`) kreslí jedním písmem, velikost podle výšky malých písmen písma, všechna slova řádku na
  společném účaří, šíře písma dokumentu jedním měřítkem stránky (0,72–1,2) a úsek řádku smí odbočit jen o ±7 %; slovo
  stojí na svém místě a kotví se ke straně vodítka. Na 13 stranách Ondřejových dokumentů 1–3 velikosti na stránku.
- **D-016 Barevný inkoust = barevnost max−min kanálu, ne sytost HSV; razítko ≠ zabarvený text.** Barevné body ležící těsně
  u tmavých tahů s nádechem stránky jsou okraje černého textu (namodralý sken); barevný proužek na okraji fotky se vybělí,
  ale do výstupu nejde; světle žlutý zvýrazňovač není inkoust. Viz deník 2026-12-08 (tři slepé uličky).
- **D-017 Kontrolní součty a číslice** (`core/sums.py`): nejistou číslici potvrdí jen souvislá řada ve sloupci, IČO, rodné
  číslo, účet (jen s kódem banky ČNB) a IBAN; nesedící identifikátor nebo neplatné datum označí i číslici, na které se motory
  shodly. Součty 2–3 čísel a dvojic jsou jen informace (náhodná shoda ~1 %).
- **D-018 Průchod naživo a přehrání** (`ui/viz.py`, `ui/busy.py`, `ui/live.py`): proces rozpoznávání hlásí události
  (stdout + `prubeh.jsonl`), okno kreslí čtecí rámečky obou motorů a umí průchod přehrát zpomaleně (F6). Karta s kolečkem
  se ukáže hned po otevření souboru.
- **D-019 Vrstvy zobrazení zrcadlově na obou plochách** (`ui/overlays.py`): lupa (Ctrl+L, Shift+kolečko), pravítka v mm,
  mřížka 10 mm, vodítka (zarovnání, účaří, bloky, kontroly, nitkový kříž); „Čisté“ vše vypne. Nic z toho není v exportu.
- **D-020 Mezera za tečkou mezi číslicemi podle obrazu** (datum „20. 4. 2025“), za desetinnou čárkou nikdy (D-012 platí).
- **D-021 Volby Ondřeje 2026-12-09:** průchod naživo vždy zapnutý (2a); přehrání F6 skutečnou rychlostí 1×, zpomalení
  Shift+F6 0,35× (3c); další sešna = přepsat pravdu výplatních pásek a změřit na nich tichou chybovost (1a).
- **D-022 Dvě varianty jednoho jádra: profil „plny“ a „rychly“** (Ondřej 2026-12-09, viz `docs/ZADANI.md`). Jeden kód
  v `core/`, profil volí, co se pustí: plný = dva motory na každém řádku, hlasování, kontroly, události pro průchod naživo;
  rychlý = cíl ≥ 3× rychlejší při ≥ 95 % kvality plného, měřeno na téže pravdě (`tests/bench_real.py --profil rychly`,
  `tests/bench.py`). Rychlý se vkládá do dalších aplikací bez Qt (proces `OCRboy-cli … --json` nebo import jádra).
  Ne dva programy: opravy rozpoznávání mají platit pro oba.
- **D-023 Měření na skutečných dokumentech** (`tests/bench_real.py`, 2026-12-09): pravda ve formátu `.grid` z PDF-boy
  v soukromém `OCR-testdata/pravda/`, výstupy a mezipaměť v `/home/claude/ocr-private/`, do repa jen `docs/MERENI_SKUTECNE.md`
  bez názvů a obsahu. Tichá chybovost se tu počítá **po slovech** (shodná slova, pak párování nejpodobnějších, zbytek
  chybí / navíc), ne zarovnáním po řádcích jako u vymyšlených stran: formulář na fotce se rozpadá na řádky jinak než pravda
  a zarovnání po řádcích počítalo sousední slova jako chyby (sken 11,5 % místo 0,34 %). Mezery se nepočítají.
- **D-024 Tesseract bez alternativ LSTM** (`lstm_choice_mode 0`) v obou profilech (2026-12-09): alternativy měnily i hlavní
  čtení. Skutečné dokumenty: tichá chybovost 0,977 → 0,806 %, čísla 88,0 → 91,4 %, slova F1 93,3 → 94,2 %; vymyšlené
  strany: tichá 1,530 → 1,504 %, čísla beze změny. Hlasování bere alternativy z PP-OCR.
- **D-022 doplněk – rychlý profil, výsledek 2026-12-09:** oba motory zůstávají (číslice se dál nerozhodují potichu), levnější
  je nastavení: Tesseract `tessdata_fast`, stránka na 24 px písma, detektor na 16 px písma a jen v obdélníku s inkoustem,
  barevné značky v polovičním rozlišení, sklon bez zkoušky čtením, určení otočení (OSD) jen když shoda motorů klesne pod
  0,75. **1,97× rychlejší** na skutečných dokumentech (6,1 → 3,1 s/str), 1,94× na vymyšlených (6,2 → 3,2 s/str); kvalita
  proti plnému: znaky 100 %, slova F1 99,8 %, čísla 97,9 %, tichá chybovost 0,91 vs 0,81 % (vymyšlené 2,07 vs 1,50 %:
  laboratoř, sklon 7°, zvlnění). **3× nedosaženo:** rozpoznávač PP-OCR (~1,5 s na stranu na 2 jádrech) je podlaha;
  Tesseract fast jako jediný motor s PP-OCR jen na sporné řádky dal 3,3 s, ale tichou chybovost 1,83 % a čísla 83 %.
  Volba profilu: `OCRboy-cli prevod … --profil rychly`, `tests/bench.py --profil rychly`, `tests/bench_real.py --profil rychly`.
- **D-025 Číslice bez čtení písmen** (`core/digits.py`, 2026-12-09, Ondřejova volba „tiché chyby čísel“): kde se oba motory
  spletou stejně, rozhoduje obraz nebo místo v řádku a znak je vždy ke kontrole. (1) o/O jako hodnota (konec řádku, před
  jednotkou „h.“/„d.“) = 0; předložka „o“ před slovem nebo číslem zůstává. (2) Čárka/tečka mezi číslicemi podle hloubky
  pod spodkem sousedních číslic (čárka ≥ 0,10 výšky číslic; účaří řádku z `typo` je na fotce příliš nepřesné).
  (3) Samotné l/I/| na konci řádku a osamocené písmeno v řádku jen označit (zbytky linek). Spolu s tím: buňka, kterou
  přečetl jen PP-OCR, se už neztratí (`pipeline.only_b`), a slovník nerozhoduje neshodu písmeno/číslice ani jednopísmenná
  slova. Skutečné dokumenty (plný): tichá chybovost 0,806 → 0,240 %, čísla 91,4 → 93,8 %, tichá čísla 14 → 2;
  vymyšlené: 1,504 → 1,192 %, žádná skupina horší; označeno 7,0 → 8,1 %.
- **D-026 Digitální PDF se čte z textové vrstvy, bez OCR** (`core/textlayer.py`, `core/digital.py`, 2026-12-10, kritika
  Ondřeje: „to není sken… ty věci jsou v PDF, měla by tam být funkce, která je prostě načte“). Stránka s **viditelnou**
  vrstvou (aspoň 30 znaků, ≥ 90 % viditelných, ≤ 2 % znaků mimo běžné písmo) dává text, velikost (z PDF po půl bodech),
  tučné a kurzívu (jméno písma, příznaky) a účaří přímo; linky z vektorové kresby (ne z obrazu: hrany fotek se kreslily
  jako linky), rastrové obrázky jako obrázky. Rozvržení, kontrolní součty a výstupy jako u skenu; nesedící IBAN nebo
  datum je chyba dokumentu, ne čtení (poznámka, ne „ke kontrole“). Svislý text se vynechá a hlásí. Neviditelná vrstva
  (skenovací aplikace, jiné OCR) se za text nebere: všech 7 dokumentů OCR-testdata zůstává na OCR. Rastrové obrázky
  uvnitř digitální strany se nečtou (technický výkres dával desítky nesmyslů ke kontrole). Ukázkové PDF od Ondřeje:
  strany 2–5 dřív tichá chybovost 0,5–5,3 % za 8–22 s, teď přesný text za 0,01 s. `load.load(…, use_layer=False)`
  čte i digitální stranu z obrazu (měření OCR proti vrstvě).
- **D-027 Střídmá typografie** (`core/typo.py`, `export/docx_out.py`, 2026-12-10, kritika: „v jednom řádku tři písma,
  dvě velikosti a něco tučně – něco je asi špatně; běžný text je konzervativní“). Obrazovka: třída velikosti potřebuje
  ≥ 12 znaků a ≥ 4 % stránky, sousední třídy do 18 % se slijí, nejvýš 3 třídy; menšina řady (buňky tabulky) dostane
  velikost řady; tučné se srovnává s mediánem 12 sousedních řádků (sken bývá nahoře tmavší), samostatné slovo jen
  o 22 % silnější a ≥ 3 znaky. Skutečné stránky: velikostí 1–3 → 1–2, tučných slov 12–46 % → 0–27 %. Word: jedna
  velikost textu pro celý dokument (medián ze zdroje, zmenšený do šířky stránky, 8–11 b.), tučné jen celé řádky,
  čísla vpravo po sloupcích, buňky bez mezery pod textem, jazyk cs-CZ.
- **D-028 Formulář bez linek podle polohy ve zdroji** (`export/form.py`, 2026-12-10): tabulka Wordu z rozvržení slévala
  popisky a hodnoty různých řad do jedné buňky; teď Word = řady s tabulátory na místech sloupců zdroje (čísla pravým
  tabulátorem), text = řady a sloupce oddělené tabulátory, Excel = řady a sloupce podle shluků začátků. Tabulky s linkami
  zůstávají tabulkami. Měření dvojic popisek → hodnota ve Wordu počítá tabulátor jako mezeru: Word 88,3 % = text.
- **D-029 Nula proti o/O** (`core/vote.py`, 2026-12-10): PP-OCR latin čte nulu jako o/O (na výplatních páskách 38 ze 108
  označených znaků). Slovo jinak celé z číslic a oddělovačů → 0 bez označení; samotná 0 jen v plném profilu, když řádek
  nemá méně znaků než obraz a nejde o předložku (v rychlém profilu dala tichou chybu: dvoumístné číslo → 0). Skutečné (plný): označeno
  10,9 → 8,1 %, tichá 0,240 % beze změny; vymyšlené beze změny. Zahodit samotné „|“ jen od Tesseractu (zbytek linky):
  zamítnuto, mění rámečky řádků a tím rozvržení (laboratoř tichých 40 → 70).
- **D-030 Fotky listů přes celý záběr a prohnuté řádky** (`core/prep.py`, `core/dewarp.py`, `core/pipeline.py`,
  2026-12-10, skutečný dokument: 22 fotek A4 mobilem, pravda ve dvou nezávislých přepisech, které se shodují na slovo).
  (1) Narovnání listu (D-040 z PDF-boy) na listu přes celý záběr bralo okraje podkladu: text zkosený o 20–25° nebo
  uříznutý spodek. Nalezený list se teď nebere, když mimo něj zůstane víc než 4 % textových komponent nebo když by
  zhoršil sklon dlouhých řádků o víc než 2,5° (sklon z řádků, ne projekcí – ta u dopisu s razítkem ukázala 3°).
  (2) Prohnutý list: sklon řádků se po stránce měnil o 1–4°, detektor pak bral do výřezu i sousední řádek. Sklon
  každého dlouhého řádku z tahů písmen → parabola podle výšky → posun sloupců (remap), když se sklon mění aspoň o 0,8°;
  0,2 s na stranu. (3) Jednotný sklon se rovná vždy, když řádek přes šířku textu stoupne o víc než 0,6 výšky písma
  (dřív rozhodovala zkouška čtením pásu, která slití řádků nepozná). Těch 22 fotek (plný): znaky 66,8 → 98,7 %,
  tichá chybovost 28,6 → 0,43 %; výplatní pásky beze změny; vymyšlené strany beze zhoršení.
- **D-031 Řádky vzhůru nohama, větší zaškrtávací políčka; čárka nad i ze slovníku zamítnuta** (`core/flip.py`,
  `core/pipeline.py`, `core/checks.py`, 2026-12-10, skutečná sada 20 skenů 100 dpi, pravda z obrazu).
  (1) Přeložený list naskenovaný jako celek má část textu otočenou o 180°; natočení stránky (prep) rozhoduje pás
  uprostřed, takže otočená část se četla jako šum (tiše). Řádek s průměrnou jistotou Tesseractu pod 0,60 se zkusí
  přečíst otočený; když tak čte aspoň o 0,20 jistěji (a nad 0,75, se slovem ze slovníku) a takových řádků jsou
  aspoň 3, přečtou se oba motory znovu i na ostatních řádcích uvnitř oblasti, které otočené čtou aspoň trochu
  jistěji, a oblast se v souřadnicích stránky otočí kolem svého středu (pořadí řádků i sloupců jako u listu ležícího
  správně; rámečky slov v okně jsou v otočené oblasti, ne přesně na inkoustu). Strana s polovinou vzhůru nohama:
  znaky 22 → 64 %, tichých 906 → 210 znaků. Jeden dva otočené řádky se neberou (razítko, podpis).
  (2) Zaškrtávací políčko až 2,8× výšky písma (dřív 2,4): formulář s drobnými popisky v 100 dpi má políčka 2,5×,
  nenašlo se ani jedno z 58 a motory je četly jako „[T]“; strana 71,6 → 76,5 %.
  (3) Zamítnuto: doplnit čárku nad i, když slovo není ve slovníku a právě jedna varianta s í je. Slovník z Tesseractu
  má tvary bez čárek a nemá některé platné tvary, takže opravoval správná slova (fotky: 4 slova horší) a chybná
  nechal (skeny: tichých jen 291 → 285). Znovu se slovníkem s četnostmi slov.
- **D-032 Čárka nad i v drobném písmu podle četnosti slov** (`core/accents.py`, `data/ces_freq_i.txt.gz`,
  `packaging/make_freq.py`, 2026-12-10, Ondřej: „1a“, wordfreq schválen). Když je písmo ve zdroji nižší než 10,5 bodu
  obrazu (sken 100 dpi ~8, fotka drobné pásky ~9; fotka A4 ~28 a 200 dpi ~12 se netýká), čárka nad í splývá s tečkou
  a oba motory se pletou shodně. Slovo, jehož varianta s prohozeným i/í je v češtině aspoň 10× častější (zipf o 1,0),
  se opraví; aspoň 2× častější se jen označí. Varianta pod zipf 1,5 nevyhrává nikdy; kus rozděleného slova na konci
  a začátku řádku se nechá (průchod až v pořadí čtení). Četnosti z wordfreq 3.1.1 (data CC BY-SA 4.0), jen slova s i/í,
  1,6 MB. Proti D-031 (slovník bez četností) nic neopravuje při větším písmu, kde motory čárku vidí.
- **D-033 Ochranný podtisk není razítko** (`core/underprint.py`, `core/pipeline.py`, 2026-12-11, krok 2a, Ondřej „2a“).
  Podtisk = barevný inkoust jednoho odstínu (koše po 5° HSV kolem vrcholu), který pokrývá ≥ 4 % stránky, je vidět v ≥ 70 %
  políček mřížky 12 × 12 a není souvislá plocha (≤ 35 % bodů uvnitř 9 × 9; barevný papír na fotce 85 %, vlnovky 0–9 %).
  Barevnost se měří nad nádechem černých tahů (jádra pod jasem 50). Na 55 skutečných stranách se našel jen na 5 dokladech.
  Maska podtisku se vynechá z masky razítek; obraz ke čtení se nemění. Zamítnuto: zesvětlit body v odstínu podtisku podle
  barevnosti – JPEG 4:2:0 rozmaže barvu do okrajů písmen (zisk 3: 14,3 → 17,5 %, zisk 1,5: 15,9 %). Zamítnuto i: linka,
  která má inkoust nad i pod sebou, je střed rozmazaného slova (znaky +0,3 b., tichá +0,6 b.).
- **D-034 Rukopis ve formuláři jako zvláštní třída** (`core/hand.py`, 2026-12-11, krok 2a). Slovo, jehož inkoust je
  o ≥ max(18, 3 MAD) světlejší než medián slov stránky, a není čisté (všechny znaky shodné, > 3 znaky, ve slovníku), dostane
  `kind = "rukou"`, znaky nejisté a poznámku „rukopis?“. Formulář pojišťovny: tisk medián 96, rukopis 123. Tiché „navíc“
  na formulářích 172 → 140 znaků. Podmínka čistého slova drží šedé popisky vymyšlených stran mimo (bez ní +1 b. označených).
- **D-035 Smlouva OCR-boy → PDF-boy, verze 1** (`core/contract.py`, `core/geom.py`, `tool.py`, `docs/SMLOUVA.md`, 2026-12-11,
  krok B, schváleno u PDF-boy 2026-12-11 00:06). MODEL.json = model dokumentu + `smlouva: 1` + `pdf` (rámečky v bodech
  stránky PDF). Předúprava zapisuje kroky geometrie (perspektiva, zvětšení, otočení o 90°, prohnutí, sklon) do `prep.geom`,
  smlouva je obrací; zdroj nese počátek a DPI obrázku na stránce. Test: slovo na posunutém skenu se sklonem 1,5° sedí pod 3 body.
- **D-036 Svědci v dokumentu a kontext věty** (`core/witness.py`, `core/context.py`, 2026-12-11, kroky A a C). Opakované
  slovo (≥ 4 znaky) s odchylkou v jednom znaku, kterou jinde dokument jistě čte aspoň 2× a 2× častěji: nejisté písmeno se
  opraví, jen když je většina ve slovníku a častější; jisté čtení se nemění (šablona čtená shodně špatně je stejně častá
  jako správná: označování dalo +0,9 b. označených za −0,003 % tiché); koncovky se nehlasují (pády); číslice jen označit
  a jen u kódů s písmeny (SPZ, VIN). RČ ↔ datum narození na téže straně (shoda potvrdí, jedna číslice rozdílu označí),
  VIN s I/O/Q označit. Pád podle přídavného jména (-ých/-ích + slovo na -i, varianta na -í běžná) jen označit s návrhem.

